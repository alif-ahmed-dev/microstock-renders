import { Composition } from "remotion";
import { F01, F02, F03, F04, F05, F06, F07 } from "./Fractal";
import { FL01, FL02, FL03, FL04, FL05, FL06, FL07 } from "./FlowField";
import { LQ01, LQ02, LQ03, LQ04, LQ05, LQ06, LQ07 } from "./Liquid";
import { TP01, TP02, TP03, TP04, TP05, TP06 } from "./Topo";
import { OP01, OP02, OP03, OP04, OP05, OP06 } from "./OpArt";
import { DC01, DC02, DC03, DC04, DC05, DC06 } from "./Deco";
import { SG01, SG02, SG03, SG04, SG05, SG06 } from "./Seigaiha";
import { HT01, HT02, HT03, HT04, HT05 } from "./Halftone";
import { F01V2, F02V2, F03V2 } from "./RemakeFractal";
import { FL01V2, FL02V2, FL06V2 } from "./RemakeFlow";
import { OP05V2, DC05V2, LQ03V2 } from "./RemakeOpDecoLiquid";
import { HT02V2, SG02V2 } from "./RemakeHalftoneSeigaiha";

const C = (id: string, component: React.FC) => (
  <Composition key={id} id={id} component={component} durationInFrames={600} fps={60} width={1280} height={720} />
);

export const PreviewCompositions = () => (
  <>
    {C("F01", F01)}
    {C("F02", F02)}
    {C("F03", F03)}
    {C("F04", F04)}
    {C("F05", F05)}
    {C("F06", F06)}
    {C("F07", F07)}
    {C("FL01", FL01)}
    {C("FL02", FL02)}
    {C("FL03", FL03)}
    {C("FL04", FL04)}
    {C("FL05", FL05)}
    {C("FL06", FL06)}
    {C("FL07", FL07)}
    {C("LQ01", LQ01)}
    {C("LQ02", LQ02)}
    {C("LQ03", LQ03)}
    {C("LQ04", LQ04)}
    {C("LQ05", LQ05)}
    {C("LQ06", LQ06)}
    {C("LQ07", LQ07)}
    {C("TP01", TP01)}
    {C("TP02", TP02)}
    {C("TP03", TP03)}
    {C("TP04", TP04)}
    {C("TP05", TP05)}
    {C("TP06", TP06)}
    {C("OP01", OP01)}
    {C("OP02", OP02)}
    {C("OP03", OP03)}
    {C("OP04", OP04)}
    {C("OP05", OP05)}
    {C("OP06", OP06)}
    {C("DC01", DC01)}
    {C("DC02", DC02)}
    {C("DC03", DC03)}
    {C("DC04", DC04)}
    {C("DC05", DC05)}
    {C("DC06", DC06)}
    {C("SG01", SG01)}
    {C("SG02", SG02)}
    {C("SG03", SG03)}
    {C("SG04", SG04)}
    {C("SG05", SG05)}
    {C("SG06", SG06)}
    {C("HT01", HT01)}
    {C("HT02", HT02)}
    {C("HT03", HT03)}
    {C("HT04", HT04)}
    {C("HT05", HT05)}
    {C("F01V2", F01V2)}
    {C("F02V2", F02V2)}
    {C("F03V2", F03V2)}
    {C("FL01V2", FL01V2)}
    {C("FL02V2", FL02V2)}
    {C("FL06V2", FL06V2)}
    {C("OP05V2", OP05V2)}
    {C("DC05V2", DC05V2)}
    {C("LQ03V2", LQ03V2)}
    {C("HT02V2", HT02V2)}
    {C("SG02V2", SG02V2)}
  </>
);
