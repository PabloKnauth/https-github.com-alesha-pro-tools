import { Composition } from "remotion";
import { calcPaco, PacoPlata, PacoProps } from "./PacoPlata";
import { MyComposition } from "./Composition";
import { WidgetsFlotantes } from "./WidgetsFlotantes";
import { MotoRokaServicio } from "./MotoRokaServicio";
import { RegalosMotoRoka } from "./RegalosMotoRoka";
import { PabloKnauth } from "./PabloKnauth";
import { BodegaRenta } from "./BodegaRenta";
import { BodegaChica } from "./BodegaChica";
import { MotoRokaCalidad } from "./MotoRokaCalidad";
import { MotoRokaCalidad2 } from "./MotoRokaCalidad2";
import { MotoRokaAditivos } from "./MotoRokaAditivos";
import { PacoPlata2, calcPaco2 } from "./PacoPlata2";
import { PacoPlata3, calcPaco3 } from "./PacoPlata3";
import { PacoPlata4, calcPaco4 } from "./PacoPlata4";
import { calcPinky, PinkyAd, PinkyProps } from "./PinkyAd";
import { calcGJ, GJProps, GrupoJoyero } from "./GrupoJoyero";
import { calcYahir, YahirProps, YahirShop } from "./YahirShop";
import { calcReplica, Replica, ReplicaProps } from "./Replica";
import { calcPK, PKViral, PKProps } from "./PKViral";
import { calcGarceRitmo, GarceRitmo, GRProps } from "./GarceRitmo";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MyComposition />
      <Composition
        id="WidgetsFlotantes"
        component={WidgetsFlotantes}
        durationInFrames={208}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="MotoRokaServicio"
        component={MotoRokaServicio}
        durationInFrames={838}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="RegalosMotoRoka"
        component={RegalosMotoRoka}
        durationInFrames={787}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="PabloKnauth"
        component={PabloKnauth}
        durationInFrames={659}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="BodegaRenta"
        component={BodegaRenta}
        durationInFrames={863}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="BodegaChica"
        component={BodegaChica}
        durationInFrames={1301}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="MotoRokaCalidad"
        component={MotoRokaCalidad}
        durationInFrames={1049}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="MotoRokaCalidad2"
        component={MotoRokaCalidad2}
        durationInFrames={1049}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="PacoPlata2"
        component={PacoPlata2}
        calculateMetadata={calcPaco2}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ voz: "", offset: 0, duration: 10, words: [], scenes: [], items: [], chapters: [], keywords: [], glints: [] }}
      />
      <Composition
        id="PacoPlata4"
        component={PacoPlata4}
        calculateMetadata={calcPaco4}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ voz: "", duration: 10, words: [], scenes: [], keywords: [], logo: "paco/marca/logo.jpg", madera: "paco4/madera.jpg" }}
      />
      <Composition
        id="PacoPlata3"
        component={PacoPlata3}
        calculateMetadata={calcPaco3}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ voz: "", offset: 0, duration: 10, words: [], keywords: [], scenes: [], items: [], chapters: [] }}
      />
      <Composition
        id="MotoRokaAditivos"
        component={MotoRokaAditivos}
        durationInFrames={1106}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="PinkyAd"
        component={PinkyAd}
        calculateMetadata={calcPinky}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ clip: "pinky/v2/clip.mp4", duration: 10, words: [] } as PinkyProps}
      />
      <Composition
        id="GrupoJoyero"
        component={GrupoJoyero}
        calculateMetadata={calcGJ}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ duration: 10, shots: [], words: [] } as GJProps}
      />
      <Composition
        id="YahirShop"
        component={YahirShop}
        calculateMetadata={calcYahir}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ video: "", duration: 10, clipDur: 10, words: [], zooms: [], widgets: [] } as YahirProps}
      />
      <Composition
        id="GarceRitmo"
        component={GarceRitmo}
        calculateMetadata={calcGarceRitmo}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ durationInFrames: 300, audio: "", shots: [], texts: [], flashes: [], leaks: [], strobes: [], trips: [] } as GRProps}
      />
      <Composition
        id="Replica"
        component={Replica}
        calculateMetadata={calcReplica}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ video: "", duration: 10, clipDur: 10, pages: [], zooms: [], flashes: [], texts: [], estilo: {} } as unknown as ReplicaProps}
      />
      <Composition id="PacoPlata" component={PacoPlata} calculateMetadata={calcPaco} durationInFrames={300} fps={30} width={1080} height={1920}
        defaultProps={{ voz: "", duration: 10, words: [], heroes: [], widgets: [], chapters: [], tags: [] } as PacoProps} />
      <Composition id="PKViral" component={PKViral} calculateMetadata={calcPK} durationInFrames={300} fps={30} width={1080} height={1920}
        defaultProps={{ duration: 10, words: [], shots: [], huds: [], bubbles: [], taps: [] } as PKProps} />
    </>
  );
};
