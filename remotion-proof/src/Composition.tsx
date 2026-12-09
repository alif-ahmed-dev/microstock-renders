import { Composition } from "remotion";
import { TestLoop } from "./TestLoop";
import { DataRain } from "./DataRain";
import { LightRays } from "./LightRays";
import { RamadanFlat } from "./RamadanFlat";
import { RippleRings } from "./RippleRings";
import { Starfield } from "./Starfield";
import { KaleidoMandala } from "./KaleidoMandala";
import {
  P07DataRainCyan,
  P08DataRainGreenMatrix,
  P09DataRainBlueSparse,
  P10DataRainPurpleSlow,
  P11DataRainRedDense,
  P07DataRainCyanV2,
  P11DataRainRedDenseV2,
} from "./DataRainVariants";
import {
  P12RaysTealPurpleTopLeft,
  P13RaysGoldRising,
  P14LeakBlueBand,
  P15LeakPinkBokeh,
  P16GodRaysGreenTop,
} from "./LightVariants";
import { P17RamadanSkyline } from "./P17RamadanSkyline";
import { P18RamadanLanternRow } from "./P18RamadanLanternRow";
import { P19RamadanCrescent } from "./P19RamadanCrescent";
import { P20RamadanLanternCloseup } from "./P20RamadanLanternCloseup";
import { P21RamadanDomes } from "./P21RamadanDomes";
import { P22RippleSingle } from "./P22RippleSingle";
import { P23RippleDual } from "./P23RippleDual";
import { P24RippleDualVertical } from "./P24RippleCorner";
import { P25RippleDots } from "./P25RippleDots";
import { P26DenseStarfield } from "./P26DenseStarfield";
import { P27SparseBlueMeteors } from "./P27SparseBlueMeteors";
import { P28ParallaxTrio } from "./P28ParallaxTrio";
import { P29PurpleNebulaTwinkle } from "./P29PurpleNebulaTwinkle";
import { P30Mandala8Fold } from "./P30Mandala8Fold";
import { P31Girih12Fold } from "./P31Girih12Fold";
import { P32TealGold6Fold } from "./P32TealGold6Fold";
import { P33Mandala10Fold } from "./P33Mandala10Fold";
import { P34AuroraGreen } from "./P34AuroraGreen";
import { P35AuroraPurplePink } from "./P35AuroraPurplePink";
import { P36AuroraBlueTeal } from "./P36AuroraBlueTeal";
import { P37AuroraGoldAmber } from "./P37AuroraGoldAmber";
import { P38AuroraBlueViolet } from "./P38AuroraBlueViolet";
import { P39BokehGoldWaves } from "./P39BokehGoldWaves";
import { P40BokehMulticolour } from "./P40BokehMulticolour";
import { P41BokehLargeGold } from "./P41BokehLargeGold";
import { P42BokehRainCyan } from "./P42BokehRainCyan";
import { P43BokehStarburstPinkGold } from "./P43BokehStarburstPinkGold";
import { P44RadarSweep } from "./P44RadarSweep";
import { P44RadarSweepV2 } from "./P44RadarSweepV2";
import { P45CircularGauges } from "./P45CircularGauges";
import { P46Equalizer, P46EqualizerV2 } from "./P46Equalizer";
import { P47DataTunnel } from "./P47DataTunnel";
import { P48HudTarget } from "./P48HudTarget";
import { P49NeonLines } from "./P49NeonLines";
import { P50LightTrails } from "./P50LightTrails";
import { P51Honeycomb } from "./P51Honeycomb";
import { P52NeonGrid } from "./P52NeonGrid";
import { P53NeonWave, P53NeonWaveV2 } from "./P53NeonWave";

export const TestLoopComposition = () => {
  return (
    <Composition
      id="TestLoop"
      component={TestLoop}
      durationInFrames={900} // 15 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};

export const PreviewCompositions = () => {
  return (
    <>
      <Composition
              id="DataRain"
              component={DataRain}
              durationInFrames={600} // 10 s at 60 fps
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="LightRays"
              component={LightRays}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="RamadanFlat"
              component={RamadanFlat}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="RippleRings"
              component={RippleRings}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="Starfield"
              component={Starfield}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="KaleidoMandala"
              component={KaleidoMandala}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P07DataRainCyan" component={P07DataRainCyan} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P07V2" component={P07DataRainCyanV2} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P08DataRainGreenMatrix" component={P08DataRainGreenMatrix} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P09DataRainBlueSparse" component={P09DataRainBlueSparse} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P10DataRainPurpleSlow" component={P10DataRainPurpleSlow} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P11DataRainRedDense" component={P11DataRainRedDense} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P11V2" component={P11DataRainRedDenseV2} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P12RaysTealPurpleTopLeft" component={P12RaysTealPurpleTopLeft} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P13RaysGoldRising" component={P13RaysGoldRising} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P14LeakBlueBand" component={P14LeakBlueBand} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P15LeakPinkBokeh" component={P15LeakPinkBokeh} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P16GodRaysGreenTop" component={P16GodRaysGreenTop} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition
              id="P17-RamadanSkyline"
              component={P17RamadanSkyline}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P18-RamadanLanternRow"
              component={P18RamadanLanternRow}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P19-RamadanCrescent"
              component={P19RamadanCrescent}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P20-RamadanLanternCloseup"
              component={P20RamadanLanternCloseup}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P21-RamadanDomes"
              component={P21RamadanDomes}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P22-RippleSingle"
              component={P22RippleSingle}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P23-RippleDual"
              component={P23RippleDual}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P24V2" component={P24RippleDualVertical} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition
              id="P25-RippleDots"
              component={P25RippleDots}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P26DenseStarfield"
              component={P26DenseStarfield}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P27SparseBlueMeteors"
              component={P27SparseBlueMeteors}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P28ParallaxTrio"
              component={P28ParallaxTrio}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P29PurpleNebulaTwinkle"
              component={P29PurpleNebulaTwinkle}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P30Mandala8Fold"
              component={P30Mandala8Fold}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P31Girih12Fold"
              component={P31Girih12Fold}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P32TealGold6Fold"
              component={P32TealGold6Fold}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P33Mandala10Fold"
              component={P33Mandala10Fold}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P34" component={P34AuroraGreen} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P35" component={P35AuroraPurplePink} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P36" component={P36AuroraBlueTeal} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P37" component={P37AuroraGoldAmber} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P38" component={P38AuroraBlueViolet} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P39" component={P39BokehGoldWaves} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P40" component={P40BokehMulticolour} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P41" component={P41BokehLargeGold} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P42" component={P42BokehRainCyan} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition id="P43" component={P43BokehStarburstPinkGold} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition
              id="P44RadarSweep"
              component={P44RadarSweep}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P44V2" component={P44RadarSweepV2} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition
              id="P45CircularGauges"
              component={P45CircularGauges}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P46Equalizer"
              component={P46Equalizer}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P46V2" component={P46EqualizerV2} durationInFrames={600} fps={60} width={1280} height={720} />
      <Composition
              id="P47DataTunnel"
              component={P47DataTunnel}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P48HudTarget"
              component={P48HudTarget}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P49NeonLines"
              component={P49NeonLines}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P50LightTrails"
              component={P50LightTrails}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P51Honeycomb"
              component={P51Honeycomb}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P52NeonGrid"
              component={P52NeonGrid}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition
              id="P53NeonWave"
              component={P53NeonWave}
              durationInFrames={600}
              fps={60}
              width={1280}
              height={720}
            />
      <Composition id="P53V2" component={P53NeonWaveV2} durationInFrames={600} fps={60} width={1280} height={720} />
    </>
  );
};
