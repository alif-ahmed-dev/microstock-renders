#!/usr/bin/env python3
"""Google Drive upload helper for the microstock render automation.

Used by the GitHub Actions poll workflow (``run_poll.py``) and usable
standalone from the command line.

Auth: takes an OAuth *access token* from the ``DRIVE_ACCESS_TOKEN``
environment variable. The workflow obtains it by exchanging the
``DRIVE_REFRESH_TOKEN`` secret (see ``poll-render.yml``). This script
never reads, prints, or logs any refresh token or client secret — the
access token is only ever sent to Google's APIs in an Authorization
header, and is never printed.

Subcommands:
  upload   --file PATH --parent FOLDER_ID [--name NAME] [--mime MIME]
           Uploads with a resumable upload (10 MB chunks) + retries.
           Prints ONLY the new Drive file ID on stdout (all other
           output goes to stderr), so callers can capture it.
  download --file-id ID --out PATH
  update   --file-id ID --file PATH [--mime MIME]
           Replaces the content of an existing Drive file in place
           (same file ID — used for manifest.json updates).

Exit codes: 0 on success, 1 on failure (message on stderr).

Requires: google-api-python-client, google-auth
(pip install google-api-python-client google-auth).
"""

import argparse
import io
import os
import sys
import time

# Google client libraries are imported lazily inside _build_service(),
# so --help and import-time checks work even before pip install.
CHUNK_SIZE = 10 * 1024 * 1024  # 10 MB, a multiple of 256 KiB as required
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = (5, 15, 45)
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


def log(msg):
    """All diagnostics go to stderr — stdout stays clean for file IDs."""
    print(msg, file=sys.stderr, flush=True)


def _retryable_error(exc):
    """True for rate-limit / transient server errors only.

    403 is retryable ONLY when it is a rate-limit error; a permission
    403 fails fast instead of burning three attempts.
    """
    status = getattr(exc, "resp", None) and exc.resp.status
    if status in RETRYABLE_STATUSES:
        return True
    if status == 403:
        try:
            body = exc.content.decode("utf-8", "ignore").lower()
        except Exception:
            body = ""
        return "ratelimit" in body or "rate limit" in body
    return False


def _build_service(access_token):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(token=access_token)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


class DriveClient:
    """Thin wrapper around the Drive v3 API (access-token auth)."""

    def __init__(self, access_token):
        if not access_token:
            raise ValueError("DRIVE_ACCESS_TOKEN is empty — the workflow "
                             "must exchange the refresh token first")
        self.service = _build_service(access_token)

    # -- uploads ------------------------------------------------------
    def upload(self, local_path, parent_id, name=None, mime="video/mp4"):
        """Resumable upload of a local file into a Drive folder.

        Returns the new Drive file ID. Retries the whole upload up to
        MAX_ATTEMPTS times on transient errors; each attempt resumes
        from the last acknowledged chunk where possible.
        """
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload

        name = name or os.path.basename(local_path)
        size = os.path.getsize(local_path)
        log(f"upload: {local_path} ({size / 1e6:.1f} MB) -> folder {parent_id} as {name}")
        last_exc = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            media = MediaFileUpload(local_path, mimetype=mime,
                                    chunksize=CHUNK_SIZE, resumable=True)
            req = self.service.files().create(
                body={"name": name, "parents": [parent_id], "mimeType": mime},
                media_body=media, fields="id")
            try:
                resp = None
                while resp is None:
                    status, resp = req.next_chunk()
                    if status:
                        log(f"  {name}: {int(status.progress() * 100)}%")
                log(f"upload done: {name} -> {resp['id']}")
                return resp["id"]
            except HttpError as exc:
                last_exc = exc
                if attempt < MAX_ATTEMPTS and _retryable_error(exc):
                    wait = BACKOFF_SECONDS[attempt - 1]
                    log(f"  {name}: transient HTTP {exc.resp.status}, "
                        f"retry {attempt}/{MAX_ATTEMPTS} in {wait}s")
                    time.sleep(wait)
                    continue
                raise
        raise last_exc  # pragma: no cover - loop always raises or returns

    # -- in-place content replacement ----------------------------------
    def update_file(self, file_id, local_path, mime="application/json"):
        """Replace the content of an existing Drive file (same file ID).

        Used for manifest.json updates — the repo variable points at
        this file ID, so it must never change.
        """
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload

        log(f"update: {local_path} -> file {file_id}")
        last_exc = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            media = MediaFileUpload(local_path, mimetype=mime,
                                    chunksize=CHUNK_SIZE, resumable=True)
            req = self.service.files().update(
                fileId=file_id, media_body=media, fields="id")
            try:
                resp = None
                while resp is None:
                    status, resp = req.next_chunk()
                log(f"update done: {file_id}")
                return resp["id"]
            except HttpError as exc:
                last_exc = exc
                if attempt < MAX_ATTEMPTS and _retryable_error(exc):
                    wait = BACKOFF_SECONDS[attempt - 1]
                    log(f"  update: transient HTTP {exc.resp.status}, "
                        f"retry {attempt}/{MAX_ATTEMPTS} in {wait}s")
                    time.sleep(wait)
                    continue
                raise
        raise last_exc  # pragma: no cover - loop always raises or returns

    # -- downloads ------------------------------------------------------
    def download(self, file_id, out_path):
        """Download a Drive file to a local path."""
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaIoBaseDownload

        log(f"download: file {file_id} -> {out_path}")
        last_exc = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                req = self.service.files().get_media(fileId=file_id)
                with io.FileIO(out_path, "wb") as fh:
                    dl = MediaIoBaseDownload(fh, req, chunksize=CHUNK_SIZE)
                    done = False
                    while not done:
                        _, done = dl.next_chunk()
                log(f"download done: {out_path}")
                return out_path
            except HttpError as exc:
                last_exc = exc
                if attempt < MAX_ATTEMPTS and _retryable_error(exc):
                    wait = BACKOFF_SECONDS[attempt - 1]
                    log(f"  download: transient HTTP {exc.resp.status}, "
                        f"retry {attempt}/{MAX_ATTEMPTS} in {wait}s")
                    time.sleep(wait)
                    continue
                raise
        raise last_exc  # pragma: no cover - loop always raises or returns


def _client_from_env():
    token = os.environ.get("DRIVE_ACCESS_TOKEN", "")
    if not token:
        print("error: DRIVE_ACCESS_TOKEN is not set", file=sys.stderr)
        sys.exit(1)
    try:
        return DriveClient(token)
    except ImportError as exc:
        print(f"error: Google client library missing ({exc}); "
              "run: pip install google-api-python-client google-auth",
              file=sys.stderr)
        sys.exit(1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_up = sub.add_parser("upload", help="upload a file, print its Drive file ID")
    p_up.add_argument("--file", required=True)
    p_up.add_argument("--parent", required=True, help="destination folder ID")
    p_up.add_argument("--name", default=None, help="Drive file name (default: basename)")
    p_up.add_argument("--mime", default="video/mp4")

    p_dl = sub.add_parser("download", help="download a Drive file")
    p_dl.add_argument("--file-id", required=True)
    p_dl.add_argument("--out", required=True)

    p_ud = sub.add_parser("update", help="replace a Drive file's content in place")
    p_ud.add_argument("--file-id", required=True)
    p_ud.add_argument("--file", required=True)
    p_ud.add_argument("--mime", default="application/json")

    args = ap.parse_args(argv)
    client = _client_from_env()
    try:
        if args.cmd == "upload":
            print(client.upload(args.file, args.parent, args.name, args.mime))
        elif args.cmd == "download":
            client.download(args.file_id, args.out)
        elif args.cmd == "update":
            print(client.update_file(args.file_id, args.file, args.mime))
    except Exception as exc:  # noqa: BLE001 - CLI must report, not traceback
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
