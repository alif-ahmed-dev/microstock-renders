// LIVE flame-corridor canvas — one WebGL2 draw per Remotion frame.
// The shader is loop-by-design (phase = fract(uTime/3.0)); uTime comes from
// flameTime(frame), so frame 0 == frame 180 == frame 900 exactly.
// COST WARNING (honest): this is a 72-step geometry raymarch + 60-step
// volumetric flame march. Each Remotion frame is a fresh page load, so the
// program COMPILES once per frame — the render step MUST probe a few frames
// on GitHub first and only then render the 180-frame segment (see workflow).
// preserveDrawingBuffer is REQUIRED — without it Remotion captures a blank
// canvas (the buffer is swapped before the screenshot).
import { FLAME_HERO, FLAME_SHADER, flameTime } from './flameShader';

const VS = `#version 300 es
layout(location=0) in vec2 p;
void main(){ gl_Position = vec4(p, 0.0, 1.0); }`;

export function drawFlameFrame(canvas: HTMLCanvasElement, frame: number): void {
  const gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true });
  if (!gl) {
    throw new Error('WebGL2 unavailable — FlamePixi needs WebGL (ANGLE/SwiftShader flags in the workflow)');
  }
  const compile = (type: number, src: string): WebGLShader => {
    const s = gl.createShader(type);
    if (!s) throw new Error('shader alloc failed');
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      throw new Error('shader compile: ' + gl.getShaderInfoLog(s));
    }
    return s;
  };
  const prog = gl.createProgram();
  if (!prog) throw new Error('program alloc failed');
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FLAME_SHADER));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    throw new Error('program link: ' + gl.getProgramInfoLog(prog));
  }
  gl.useProgram(prog);
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const uRes = gl.getUniformLocation(prog, 'uResolution');
  const uTime = gl.getUniformLocation(prog, 'uTime');
  const uOpen = gl.getUniformLocation(prog, 'uOpen');
  const uLight = gl.getUniformLocation(prog, 'uLightMode');
  const uCam = gl.getUniformLocation(prog, 'uCamMode');
  gl.viewport(0, 0, canvas.width, canvas.height);
  if (uRes) gl.uniform2f(uRes, canvas.width, canvas.height);
  if (uTime) gl.uniform1f(uTime, flameTime(frame));
  if (uOpen) gl.uniform1f(uOpen, FLAME_HERO.uOpen);
  if (uLight) gl.uniform1i(uLight, FLAME_HERO.uLightMode);
  if (uCam) gl.uniform1i(uCam, FLAME_HERO.uCamMode);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
