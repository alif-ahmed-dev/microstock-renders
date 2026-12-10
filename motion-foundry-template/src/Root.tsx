// Motion Foundry template library — Remotion root.
// 10 niche templates, each 1280x720, 600 frames (10 s), 60 fps.
// Every composition takes TemplateProps { seed, speed?, density? }.
// The workflow renders at --scale=3 for 4K finals.

import { Composition } from "remotion";
import { DataRain } from "./DataRain";
import { AuroraCurtains } from "./AuroraCurtains";
import { RamadanFlat } from "./RamadanFlat";
import { HudRadar } from "./HudRadar";
import { Honeycomb } from "./Honeycomb";
import { BokehField } from "./BokehField";
import { RippleRings } from "./RippleRings";
import { Starfield } from "./Starfield";
import { KaleidoMandala } from "./KaleidoMandala";
import { NeonLines } from "./NeonLines";
import { Generated } from "./Generated";
import { TEMPLATE_DEFAULT_SEEDS, TemplatePropsSchema } from "./types";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DataRain"
        component={DataRain}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["data-rain"] }}
      />
      <Composition
        id="AuroraCurtains"
        component={AuroraCurtains}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["aurora-curtains"] }}
      />
      <Composition
        id="RamadanFlat"
        component={RamadanFlat}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["ramadan-flat"] }}
      />
      <Composition
        id="HudRadar"
        component={HudRadar}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["hud-radar"] }}
      />
      <Composition
        id="Honeycomb"
        component={Honeycomb}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["honeycomb"] }}
      />
      <Composition
        id="BokehField"
        component={BokehField}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["bokeh-field"] }}
      />
      <Composition
        id="RippleRings"
        component={RippleRings}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["ripple-rings"] }}
      />
      <Composition
        id="Starfield"
        component={Starfield}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["starfield"] }}
      />
      <Composition
        id="KaleidoMandala"
        component={KaleidoMandala}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["kaleido-mandala"] }}
      />
      <Composition
        id="NeonLines"
        component={NeonLines}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: TEMPLATE_DEFAULT_SEEDS["neon-lines"] }}
      />
      <Composition
        id="Generated"
        component={Generated}
        schema={TemplatePropsSchema}
        durationInFrames={600}
        fps={60}
        width={1280}
        height={720}
        defaultProps={{ seed: 1 }}
      />
    </>
  );
};
