// Joyería Paco .925 — serie "El mundo de la plata" v2 (dic 2026, correcciones del cliente):
// tomas 3D realistas a pantalla completa (sfx/paco_blender2.py), identidad de marca constante (logo, negro/dorado/plata,
// serie y episodio, barra de progreso dorada), más movimiento (empujes de cámara, golpes de zoom, transiciones con
// destello), interacción (gancho con pregunta, encuesta, chat cliente↔negocio, próximo video, compartir) y
// posicionamiento ("Dato de experto"). Escenas y tiempos: sfx/paco_specs2.py. Audio (voz + música original + SFX
// de myinstants) se mezcla aparte con sfx/paco_mezcla.py; el render va mudo.
import React from "react";
import { AbsoluteFill, CalculateMetadataFunction, Easing, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Icono } from "./PacoPlata";

const SANS = "PacoSans, Montserrat, sans-serif";
const SERIF = "PacoSerif, Georgia, serif";
const GOLD = "#d4af37";
const GOLD2 = "#f3d97a";
const GOLD_GRAD = `linear-gradient(180deg, #fbe9a6 0%, ${GOLD2} 30%, ${GOLD} 62%, #a8831f 100%)`;
const INK = "#0b0b0d";
const GLASS = "linear-gradient(180deg, rgba(28,26,22,0.78), rgba(10,10,12,0.82))";
const SHOT_SECONDS = 4; // cada toma: 60 fotogramas renderizados → interpolados a 120 (4 s)

type W = { w: string; s: number; e: number; sent: number };
type Scene = { at: number; until: number; shot: string; zoom: [number, number]; split?: [string, string] | null; dim?: number };
type Item = { type: string; at: number; until: number; [k: string]: any };
export type Paco2Props = {
  voz: string; offset: number; duration: number; words: W[]; scenes: Scene[]; items: Item[];
  chapters: { at: number; until: number; n: string; label: string }[]; keywords: string[]; glints: number[]; episode?: string;
};
export const calcPaco2: CalculateMetadataFunction<Paco2Props> = ({ props }) => ({ durationInFrames: Math.ceil(props.duration * 30) });

const useT = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return { f, fps, t: f / fps };
};
const sp = (f: number, fps: number, at: number, damping = 13) => spring({ frame: f - at * fps, fps, config: { damping, mass: 0.7 } });
// aparece con resorte y se va con fundido + subida
const life = (f: number, fps: number, at: number, until: number) => {
  const i = sp(f, fps, at);
  const o = interpolate(f / fps, [until - 0.22, until], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return Math.min(i, o);
};
const norm = (s: string) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9.ñ]/g, "");

// ───────────── tomas 3D ─────────────
// dentro de su <Sequence>: t es el tiempo transcurrido de la escena
const Shot: React.FC<{ s: Scene; name: string; clip?: string }> = ({ s, name, clip }) => {
  const { t } = useT();
  const dur = s.until - s.at;
  const rate = Math.min(1.4, Math.max(0.5, SHOT_SECONDS / dur)); // la toma cubre toda la escena (lenta o rápida)
  const u = Math.min(1, Math.max(0, t / dur));
  const z = interpolate(Easing.inOut(Easing.sin)(u), [0, 1], s.zoom);
  // entrada: golpe de zoom + desenfoque que se aclara (transición dinámica)
  const enter = interpolate(t, [0, 0.35], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  return (
    <AbsoluteFill style={{ overflow: "hidden", clipPath: clip }}>
      <AbsoluteFill style={{ transform: `scale(${z * (1 + 0.12 * enter)}) rotate(${enter * -2}deg)`, filter: `blur(${enter * 14}px) brightness(${1 - (s.dim ?? 0) * 0.55})` }}>
        <OffthreadVideo src={staticFile(`paco2/tomas/${name}.mp4`)} muted playbackRate={rate} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Escenas: React.FC<{ scenes: Scene[] }> = ({ scenes }) => {
  const { fps } = useT();
  return (
    <>
      {scenes.map((s, i) => {
        const from = Math.round(s.at * fps);
        const len = Math.max(1, Math.round((s.until - s.at) * fps) + 2);
        return (
          <Sequence key={i} from={from} durationInFrames={len} layout="none">
            <SceneAbs s={s} />
          </Sequence>
        );
      })}
    </>
  );
};
const SceneAbs: React.FC<{ s: Scene }> = ({ s }) => {
  if (s.split) {
    return (
      <>
        <Shot s={s} name={s.split[0]} clip="inset(0 50% 0 0)" />
        <Shot s={s} name={s.split[1]} clip="inset(0 0 0 50%)" />
      </>
    );
  }
  return <Shot s={s} name={s.shot} />;
};

// ───────────── marca y ambiente ─────────────
const Bokeh: React.FC = () => {
  const { t } = useT();
  const dots = Array.from({ length: 16 }, (_, i) => ({
    x: (i * 263) % 1080, y: 60 + ((i * 397) % 640), r: 26 + ((i * 53) % 60), sp: 0.15 + (i % 5) * 0.05, ph: i * 1.7,
  }));
  return (
    <AbsoluteFill style={{ mixBlendMode: "screen", pointerEvents: "none" }}>
      {dots.map((d, i) => (
        <div key={i} style={{
          position: "absolute", left: d.x + Math.sin(t * d.sp + d.ph) * 30, top: d.y + Math.cos(t * d.sp * 0.8 + d.ph) * 20, width: d.r * 2, height: d.r * 2,
          borderRadius: "50%", background: `radial-gradient(circle, rgba(243,217,122,${0.5 + 0.2 * Math.sin(t * 1.3 + d.ph)}) 0%, rgba(212,175,55,0.22) 45%, transparent 70%)`,
          filter: "blur(3px)",
        }} />
      ))}
    </AbsoluteFill>
  );
};

const Vineta: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse 85% 70% at 50% 52%, transparent 55%, rgba(0,0,0,0.62) 100%)" }} />
);

const MarcoMarca: React.FC<{ duration: number; episode?: string }> = ({ duration, episode }) => {
  const { f, fps, t } = useT();
  const inn = sp(f, fps, 0.05, 16);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {/* barra de progreso dorada (retención) */}
      <div style={{ position: "absolute", top: 0, left: 0, height: 9, width: `${(t / duration) * 100}%`, background: GOLD_GRAD, boxShadow: "0 0 18px rgba(243,217,122,0.7)" }} />
      {/* logo fijo */}
      <div style={{ position: "absolute", top: 56, left: 48, display: "flex", alignItems: "center", gap: 18, opacity: inn, transform: `translateX(${(1 - inn) * -40}px)` }}>
        <div style={{ width: 104, height: 104, borderRadius: 22, background: "#fff", overflow: "hidden", boxShadow: `0 0 0 3px ${GOLD}, 0 10px 30px rgba(0,0,0,0.5)` }}>
          <Img src={staticFile("paco/marca/logo.jpg")} style={{ width: 104, height: 104 }} />
        </div>
        <div style={{ fontFamily: SERIF, color: "#fff", lineHeight: 1.05 }}>
          <div style={{ fontSize: 34, letterSpacing: 2 }}>PACO<span style={{ color: GOLD2 }}>.925</span></div>
          <div style={{ fontFamily: SANS, fontSize: 19, fontWeight: 700, letterSpacing: 5, color: "rgba(255,255,255,0.75)" }}>JOYERÍA</div>
        </div>
      </div>
      {/* serie */}
      <div style={{ position: "absolute", top: 70, right: 48, textAlign: "right", opacity: inn, fontFamily: SANS }}>
        <div style={{ fontSize: 19, fontWeight: 800, letterSpacing: 5, color: GOLD2 }}>EL MUNDO DE LA PLATA</div>
        {episode ? <div style={{ marginTop: 8, display: "inline-block", padding: "6px 16px", borderRadius: 30, border: `2px solid ${GOLD}`, color: "#fff", fontSize: 20, fontWeight: 800, letterSpacing: 3 }}>{episode}</div> : null}
      </div>
      {/* filetes dorados del marco */}
      <div style={{ position: "absolute", left: 40, right: 40, bottom: 52, height: 2, background: `linear-gradient(90deg, transparent, ${GOLD}, transparent)`, opacity: 0.7 }} />
    </AbsoluteFill>
  );
};

// destello metálico (cambios de escena y momentos clave)
const Destello: React.FC<{ at: number; strong?: boolean }> = ({ at, strong }) => {
  const { f, fps } = useT();
  const u = (f - at * fps) / 16;
  if (u < 0 || u > 1) return null;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden", mixBlendMode: "screen" }}>
      <div style={{ position: "absolute", top: -500, bottom: -500, width: 300, left: interpolate(u, [0, 1], [-600, 1600]), transform: "rotate(20deg)",
        background: "linear-gradient(90deg, transparent, rgba(255,246,214,0.6), transparent)", filter: "blur(8px)" }} />
      <AbsoluteFill style={{ background: GOLD2, opacity: interpolate(u, [0, 0.12, 0.45], [0, strong ? 0.35 : 0.18, 0], { extrapolateRight: "clamp" }) }} />
    </AbsoluteFill>
  );
};

// ───────────── subtítulos ─────────────
const Subtitulos: React.FC<{ words: W[]; keys: string[] }> = ({ words, keys }) => {
  const { f, fps, t } = useT();
  const pages: W[][] = [];
  let cur: W[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const nx = words[i + 1];
    if (/[.,;:?!]$/.test(w.w) || cur.length >= 3 || !nx || nx.sent !== w.sent || nx.s - w.e > 0.3) { pages.push(cur); cur = []; }
  });
  const idx = pages.findIndex((p, i) => t >= p[0].s - 0.06 && t < (pages[i + 1] ? pages[i + 1][0].s - 0.06 : p[p.length - 1].e + 0.5));
  if (idx < 0) return null;
  const pg = pages[idx];
  const pin = sp(f, fps, pg[0].s - 0.06, 14);
  return (
    <div style={{ position: "absolute", top: 250, left: 60, right: 60, display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "baseline", gap: "0 36px",
      fontFamily: SANS, transform: `translateY(${(1 - pin) * 26}px) scale(${0.94 + 0.06 * pin})`, opacity: Math.min(1, pin * 1.6) }}>
      {pg.map((w, i) => {
        const on = t >= w.s - 0.03;
        const key = keys.includes(norm(w.w));
        const act = on && t < w.e + 0.04;
        return (
          <span key={i} style={{
            fontSize: key ? 88 : 74, fontWeight: 900, lineHeight: 1.08, letterSpacing: -1, display: "inline-block",
            transform: `scale(${act ? 1.05 : 1}) translateY(${act ? -4 : 0}px)`,
            ...(key && on
              ? { backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent", filter: "drop-shadow(0 4px 10px rgba(0,0,0,0.85)) drop-shadow(0 0 18px rgba(212,175,55,0.45))" }
              : { color: on ? "#fff" : "rgba(255,255,255,0.5)", textShadow: "0 4px 16px rgba(0,0,0,0.9)" }),
          }}>{w.w}</span>
        );
      })}
    </div>
  );
};

// ───────────── capítulos ─────────────
const Capitulo: React.FC<{ c: { at: number; until: number; n: string; label: string } }> = ({ c }) => {
  const { f, fps } = useT();
  const o = life(f, fps, c.at, c.until);
  if (o <= 0.001) return null;
  return (
    <div style={{ position: "absolute", top: 470, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * -20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16, padding: "12px 30px 12px 12px", borderRadius: 60, background: GLASS, border: `2px solid ${GOLD}`,
        boxShadow: "0 10px 30px rgba(0,0,0,0.5)", fontFamily: SANS }}>
        <div style={{ width: 52, height: 52, borderRadius: 26, background: GOLD_GRAD, color: INK, fontWeight: 900, fontSize: 30, display: "flex", alignItems: "center", justifyContent: "center" }}>{c.n}</div>
        <div style={{ color: "#fff", fontWeight: 900, fontSize: 32, letterSpacing: 2 }}>{c.label}</div>
      </div>
    </div>
  );
};

// ───────────── elementos ─────────────
const Card: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div style={{ background: GLASS, border: "1.5px solid rgba(243,217,122,0.45)", borderRadius: 34, boxShadow: "0 24px 60px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.12)",
    backdropFilter: "blur(14px)", fontFamily: SANS, color: "#fff", ...style }}>{children}</div>
);

const Gancho: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at + 0.05, it.until);
  const st = t >= it.stampAt ? sp(f, fps, it.stampAt, 9) : 0;
  const shake = t >= it.stampAt && t < it.stampAt + 0.25 ? Math.sin(f * 2.4) * 8 : 0;
  return (
    <div style={{ position: "absolute", top: 1180, width: "100%", textAlign: "center", fontFamily: SANS, opacity: o }}>
      <div style={{ fontSize: 64, fontWeight: 900, color: "#fff", letterSpacing: 1, textShadow: "0 6px 20px rgba(0,0,0,0.9)", transform: `translateY(${(1 - o) * 40}px)` }}>{it.big}</div>
      <div style={{ fontSize: 170, fontWeight: 900, lineHeight: 1, letterSpacing: -4, color: "#0d0d0f", WebkitTextStroke: `8px ${GOLD2}`, paintOrder: "stroke fill",
        textShadow: `0 0 40px rgba(243,217,122,0.5)`, transform: `scale(${0.7 + 0.3 * o})` }}>{it.accent}</div>
      {st > 0 ? (
        <div style={{ marginTop: 26, display: "inline-block", padding: "14px 34px", border: `6px solid ${it.stampColor ?? "#ff4d3d"}`, borderRadius: 14, color: it.stampColor ?? "#ff4d3d", fontWeight: 900, fontSize: 64,
          background: "rgba(10,10,12,0.85)", transform: `rotate(-7deg) scale(${interpolate(st, [0, 1], [2.4, 1])}) translateX(${shake}px)`, opacity: Math.min(1, st * 3) }}>{it.stamp}</div>
      ) : null}
    </div>
  );
};

const Encuesta: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const pick = t >= it.pickAt ? sp(f, fps, it.pickAt, 12) : 0;
  const pct = Math.round(interpolate(pick, [0, 1], [0, 78]));
  return (
    <div style={{ position: "absolute", right: 50, top: 640, opacity: o, transform: `translateX(${(1 - o) * 80}px) rotate(3deg)` }}>
      <Card style={{ width: 400, padding: "22px 24px" }}>
        <div style={{ fontWeight: 900, fontSize: 34 }}>{it.q} 🤔</div>
        {[it.a1, it.a2].map((x: string, i: number) => (
          <div key={i} style={{ position: "relative", marginTop: 14, height: 62, borderRadius: 18, overflow: "hidden", background: "rgba(255,255,255,0.1)", border: "1.5px solid rgba(255,255,255,0.2)" }}>
            <div style={{ position: "absolute", inset: 0, width: `${i === 0 ? pct : 100 - pct > 0 && pick > 0 ? 100 - pct : 0}%`, background: i === 0 ? GOLD_GRAD : "rgba(255,255,255,0.18)" }} />
            <div style={{ position: "relative", display: "flex", justifyContent: "space-between", alignItems: "center", height: "100%", padding: "0 18px", fontWeight: 900, fontSize: 28, color: i === 0 && pick > 0.5 ? INK : "#fff" }}>
              <span>{x}</span>{pick > 0 ? <span>{i === 0 ? pct : 100 - pct}%</span> : null}
            </div>
          </div>
        ))}
        <div style={{ marginTop: 12, fontSize: 22, fontWeight: 700, color: GOLD2 }}>Cuéntanos en comentarios 👇</div>
      </Card>
    </div>
  );
};

const Serie: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps } = useT();
  const o = life(f, fps, it.at, it.until);
  const line = sp(f, fps, it.at + 0.15, 20);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: o }}>
      <div style={{ textAlign: "center", transform: `scale(${0.9 + 0.1 * o})` }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 30, letterSpacing: 10, color: GOLD2 }}>EL MUNDO DE LA PLATA</div>
        <div style={{ margin: "22px auto", width: 520 * line, height: 3, background: GOLD_GRAD }} />
        <div style={{ fontFamily: SERIF, fontSize: 78, color: "#fff", lineHeight: 1.12, padding: "0 70px", textShadow: "0 6px 30px rgba(0,0,0,0.8)" }}>{it.title}</div>
        <div style={{ margin: "22px auto 0", width: 520 * line, height: 3, background: GOLD_GRAD }} />
        <div style={{ marginTop: 22, fontFamily: SANS, fontWeight: 700, fontSize: 26, letterSpacing: 6, color: "rgba(255,255,255,0.8)" }}>CON JOYERÍA PACO .925</div>
      </div>
    </AbsoluteFill>
  );
};

const Azufre: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const u = t - it.at;
  return (
    <AbsoluteFill style={{ opacity: o, pointerEvents: "none" }}>
      {Array.from({ length: 14 }, (_, i) => {
        const ang = i * 2.4 + u * (0.4 + (i % 3) * 0.15);
        const rad = interpolate(u, [0, 2.5], [620, 230 + (i % 4) * 40], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
        return (
          <div key={i} style={{ position: "absolute", left: 540 + Math.cos(ang) * rad * 0.9 - 34, top: 1060 + Math.sin(ang) * rad * 0.55 - 34, width: 68, height: 68, borderRadius: 34,
            background: `radial-gradient(circle at 35% 30%, #fff6c4, ${GOLD2} 40%, ${GOLD} 75%)`, boxShadow: "0 0 24px rgba(243,217,122,0.7)",
            display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 900, fontSize: 34, color: "#3a2b00",
            transform: `scale(${0.7 + 0.3 * Math.sin(u * 3 + i)})` }}>S</div>
        );
      })}
      <div style={{ position: "absolute", top: 600, width: "100%", textAlign: "center" }}>
        <span style={{ padding: "10px 26px", borderRadius: 40, background: GOLD_GRAD, color: INK, fontFamily: SANS, fontWeight: 900, fontSize: 32, letterSpacing: 2 }}>AZUFRE (S) EN EL AMBIENTE</span>
      </div>
    </AbsoluteFill>
  );
};

const Formula: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: 1430, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 60}px)` }}>
      <Card style={{ padding: "22px 40px", textAlign: "center" }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 76, letterSpacing: 1, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent" }}>{it.text}</div>
        <div style={{ fontSize: 30, fontWeight: 700, opacity: 0.9 }}>{it.sub}</div>
      </Card>
    </div>
  );
};

const Experto: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", left: 50, top: 1500, opacity: o, transform: `translateX(${(1 - o) * -90}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16, padding: "14px 26px 14px 14px", borderRadius: 50, background: "#fff", boxShadow: `0 0 0 3px ${GOLD}, 0 16px 40px rgba(0,0,0,0.5)`, fontFamily: SANS }}>
        <div style={{ width: 62, height: 62, borderRadius: 31, overflow: "hidden", background: "#fff", border: `2px solid ${GOLD}` }}>
          <Img src={staticFile("paco/marca/logo.jpg")} style={{ width: 62, height: 62 }} />
        </div>
        <div>
          <div style={{ fontSize: 18, fontWeight: 900, letterSpacing: 3, color: "#a8831f" }}>DATO DE EXPERTO · PACO .925</div>
          <div style={{ fontSize: 34, fontWeight: 900, color: INK }}>{it.text}</div>
        </div>
      </div>
    </div>
  );
};

const Factores: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const ICONK: Record<string, string> = { ph: "ph", sudor: "sudor", humedad: "gota", perfume: "perfume", cosmetico: "crema" };
  const speed = t >= it.speedAt ? sp(f, fps, it.speedAt, 14) : 0;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <div style={{ position: "absolute", top: 640, left: 60, right: 60, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 26 }}>
        {it.list.map((x: any, i: number) => {
          const p = t >= x.at ? sp(f, fps, x.at, 10) : 0;
          return (
            <div key={i} style={{ width: 270, textAlign: "center", opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 70}px) scale(${0.6 + 0.4 * p}) rotate(${(1 - p) * (i % 2 ? 8 : -8)}deg)` }}>
              <div style={{ display: "flex", justifyContent: "center" }}><Icono k={ICONK[x.icon] ?? x.icon} size={170} /></div>
              <div style={{ marginTop: 10, fontFamily: SANS, fontWeight: 900, fontSize: 32, color: "#fff", textShadow: "0 4px 14px rgba(0,0,0,0.9)" }}>{x.label}</div>
            </div>
          );
        })}
      </div>
      {speed > 0 ? (
        <div style={{ position: "absolute", top: 1480, width: "100%", display: "flex", justifyContent: "center" }}>
          <Card style={{ padding: "18px 30px", display: "flex", alignItems: "center", gap: 22, transform: `scale(${speed})` }}>
            <div style={{ fontWeight: 900, fontSize: 34 }}>OSCURECIMIENTO</div>
            <div style={{ width: 300, height: 26, borderRadius: 13, background: "rgba(255,255,255,0.15)", overflow: "hidden" }}>
              <div style={{ width: `${30 + 70 * speed}%`, height: "100%", background: "linear-gradient(90deg, #d7d9de, #6b5a3a, #1a1a1e)" }} />
            </div>
            <div style={{ fontWeight: 900, fontSize: 40, color: "#ff8a5c" }}>⏩</div>
          </Card>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const Comparar: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const days = Math.round(interpolate(t, [it.at, it.until - 0.4], [1, 30], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const fast = t >= it.fastAt ? sp(f, fps, it.fastAt, 12) : 0;
  const Lbl: React.FC<{ x: number; text: string; tone: string }> = ({ x, text, tone }) => (
    <div style={{ position: "absolute", left: x, top: 1440, width: 540, display: "flex", justifyContent: "center" }}>
      <div style={{ padding: "10px 26px", borderRadius: 30, background: tone, color: INK, fontFamily: SANS, fontWeight: 900, fontSize: 32, letterSpacing: 2 }}>{text}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <div style={{ position: "absolute", left: 538, top: 0, bottom: 0, width: 4, background: GOLD_GRAD, boxShadow: "0 0 20px rgba(243,217,122,0.8)" }} />
      <Lbl x={0} text={it.la} tone="#e9eaee" />
      <Lbl x={540} text={it.lb} tone={GOLD_GRAD} />
      <div style={{ position: "absolute", top: 1540, width: "100%", textAlign: "center", fontFamily: SANS }}>
        <span style={{ padding: "10px 24px", borderRadius: 30, background: "rgba(0,0,0,0.7)", border: "1.5px solid rgba(255,255,255,0.3)", color: "#fff", fontWeight: 800, fontSize: 30 }}>
          Mismo modelo · día {days}
        </span>
      </div>
      {fast > 0 ? (
        <div style={{ position: "absolute", left: 540, top: 640, width: 540, textAlign: "center" }}>
          <span style={{ display: "inline-block", padding: "12px 26px", borderRadius: 16, background: "#ff5b3a", color: "#fff", fontFamily: SANS, fontWeight: 900, fontSize: 38, transform: `scale(${fast}) rotate(-4deg)` }}>MÁS RÁPIDO ⚡</span>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const Sello925: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const c = it.colorAt != null && t >= it.colorAt ? sp(f, fps, it.colorAt, 16) : 0;
  return (
    <div style={{ position: "absolute", top: 1380, width: "100%", display: "flex", justifyContent: "center", gap: 22, opacity: o, transform: `translateY(${(1 - o) * 70}px)` }}>
      <div style={{ width: 230, height: 230, borderRadius: 115, background: "radial-gradient(circle at 35% 30%, #ffffff, #d7d9de 45%, #8d9199 85%)",
        boxShadow: `0 0 0 6px ${GOLD}, 0 20px 50px rgba(0,0,0,0.6)`, display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: SERIF, fontSize: 84, color: "#2b2d33", transform: `rotate(${(1 - o) * -90}deg)` }}>.925</div>
      <Card style={{ padding: "22px 28px", alignSelf: "center" }}>
        <div style={{ fontSize: 34, fontWeight: 900 }}>{it.sub}</div>
        <div style={{ marginTop: 10, fontSize: 28, fontWeight: 700, color: c > 0.5 ? "#ffb36b" : "rgba(255,255,255,0.8)" }}>{it.sub2 ?? (c > 0.5 ? "y también puede oscurecerse" : "la más usada en joyería")}</div>
      </Card>
    </div>
  );
};

const Chat: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const r = t >= it.rAt ? sp(f, fps, it.rAt, 12) : 0;
  const typing = t >= it.at + 0.6 && t < it.rAt;
  const Bubble: React.FC<{ me?: boolean; children: React.ReactNode; p: number }> = ({ me, children, p }) => (
    <div style={{ display: "flex", justifyContent: me ? "flex-end" : "flex-start", marginTop: 18, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 30}px) scale(${0.85 + 0.15 * p})` }}>
      <div style={{ maxWidth: 640, padding: "20px 26px", borderRadius: 30, borderBottomRightRadius: me ? 6 : 30, borderBottomLeftRadius: me ? 30 : 6,
        background: me ? GOLD_GRAD : "#fff", color: INK, fontFamily: SANS, fontWeight: 800, fontSize: 34, lineHeight: 1.25, boxShadow: "0 14px 34px rgba(0,0,0,0.45)" }}>{children}</div>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: 1080, opacity: o }}>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 24, letterSpacing: 3, color: "rgba(255,255,255,0.8)" }}>💬 TU CLIENTE PREGUNTA…</div>
      <Bubble p={sp(f, fps, it.at, 12)}>{it.q}</Bubble>
      {typing ? <Bubble me p={1}><span style={{ letterSpacing: 6 }}>{"•••".slice(0, 1 + (Math.floor(f / 6) % 3))}</span></Bubble> : null}
      {r > 0 ? <Bubble me p={r}>{it.r}</Bubble> : null}
    </div>
  );
};

const Tachado: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const x = interpolate(t - it.at, [0.25, 0.6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const g = t >= it.goodAt ? sp(f, fps, it.goodAt, 10) : 0;
  return (
    <div style={{ position: "absolute", top: 1180, width: "100%", textAlign: "center", fontFamily: SANS, opacity: o }}>
      <div style={{ position: "relative", display: "inline-block", fontSize: 92, fontWeight: 900, color: "rgba(255,255,255,0.85)", opacity: 1 - g * 0.55 }}>
        {it.bad}
        <div style={{ position: "absolute", left: -10, top: "52%", height: 14, width: `${x * 104}%`, background: "#ff4d3d", borderRadius: 7, transform: "rotate(-4deg)" }} />
      </div>
      {g > 0 ? (
        <div style={{ marginTop: 26, display: "inline-flex", alignItems: "center", gap: 18, padding: "18px 40px", borderRadius: 60, background: GOLD_GRAD, color: INK,
          fontWeight: 900, fontSize: 66, transform: `scale(${g})`, boxShadow: "0 0 50px rgba(243,217,122,0.6)" }}>✓ {it.good}</div>
      ) : null}
    </div>
  );
};

const Proximo: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const bell = Math.sin((t - it.at) * 14) * Math.max(0, 1 - (t - it.at) * 0.8) * 18;
  return (
    <div style={{ position: "absolute", top: 1180, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 80}px)` }}>
      <Card style={{ width: 860, padding: "28px 34px", display: "flex", gap: 26, alignItems: "center" }}>
        <div style={{ fontSize: 86, transform: `rotate(${bell}deg)` }}>🔔</div>
        <div>
          <div style={{ fontSize: 24, fontWeight: 900, letterSpacing: 5, color: GOLD2 }}>{it.kicker}</div>
          <div style={{ fontFamily: SERIF, fontSize: 50, lineHeight: 1.1, marginTop: 6 }}>{it.text}</div>
        </div>
      </Card>
    </div>
  );
};

const Cierre: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = sp(f, fps, it.at, 15);
  const b = t >= it.at + 0.45 ? sp(f, fps, it.at + 0.45, 10) : 0;
  const c = t >= it.at + 0.9 ? sp(f, fps, it.at + 0.9, 12) : 0;
  const tap = t > it.at + 1.6 ? 1 - 0.06 * Math.max(0, Math.sin((t - it.at - 1.6) * 7)) : 1;
  return (
    <AbsoluteFill style={{ background: `rgba(6,6,7,${0.72 * o})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ textAlign: "center", opacity: o, transform: `scale(${0.8 + 0.2 * o})` }}>
        <div style={{ width: 520, height: 520, margin: "0 auto", borderRadius: 44, overflow: "hidden", background: "#fff", boxShadow: `0 0 0 6px ${GOLD}, 0 0 80px rgba(243,217,122,0.45)` }}>
          <Img src={staticFile("paco/marca/logo.jpg")} style={{ width: 520, height: 520 }} />
        </div>
        <div style={{ marginTop: 34, fontFamily: SANS, fontWeight: 700, fontSize: 30, letterSpacing: 6, color: GOLD2 }}>ESPECIALISTAS EN PLATA .925 AL MAYOREO</div>
        <div style={{ marginTop: 14, fontFamily: SANS, fontWeight: 900, fontSize: 58, color: "#fff" }}>{it.web}</div>
        <div style={{ marginTop: 30, display: "inline-block", padding: "22px 70px", borderRadius: 60, background: GOLD_GRAD, color: INK, fontFamily: SANS, fontWeight: 900, fontSize: 54,
          transform: `scale(${b * tap})`, boxShadow: "0 0 40px rgba(243,217,122,0.6)" }}>SÍGUENOS ＋</div>
        <div style={{ marginTop: 34, fontFamily: SANS, fontWeight: 800, fontSize: 32, color: "#fff", opacity: c, transform: `translateY(${(1 - c) * 20}px)` }}>↗ {it.share}</div>
      </div>
    </AbsoluteFill>
  );
};


// ───── guion 2: consejo numerado ─────
const Consejo: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const m = it.markAt != null && t >= it.markAt ? sp(f, fps, it.markAt, 9) : 0;
  return (
    <div style={{ position: "absolute", top: 1250, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 90}px)` }}>
      <Card style={{ width: 900, padding: "26px 34px", display: "flex", alignItems: "center", gap: 28 }}>
        <div style={{ fontFamily: SERIF, fontSize: 150, lineHeight: 0.9, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent",
          transform: `scale(${0.6 + 0.4 * o})` }}>{String(it.n).padStart(2, "0")}</div>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: 5, color: GOLD2 }}>CONSEJO {it.n} DE {it.total ?? 5}</div>
          <div style={{ fontSize: 44, fontWeight: 900, lineHeight: 1.1, marginTop: 8 }}>{it.title}</div>
          <div style={{ display: "flex", gap: 10, marginTop: 16 }}>
            {Array.from({ length: it.total ?? 5 }).map((_, i) => (
              <div key={i} style={{ width: 46, height: 8, borderRadius: 4, background: i < it.n ? GOLD_GRAD : "rgba(255,255,255,0.2)" }} />
            ))}
          </div>
        </div>
        <div style={{ position: "relative", transform: `rotate(${(1 - o) * 25}deg)` }}>
          <Icono k={it.icon} size={150} />
          {m > 0 ? (
            <div style={{ position: "absolute", right: -14, bottom: -10, width: 70, height: 70, borderRadius: 35, display: "flex", alignItems: "center", justifyContent: "center",
              background: it.mark === "x" ? "#ff4d3d" : "#2ecc71", color: "#fff", fontSize: 44, fontWeight: 900, border: "4px solid #fff",
              transform: `scale(${m})` }}>{it.mark === "x" ? "✕" : "✓"}</div>
          ) : null}
        </div>
      </Card>
    </div>
  );
};

// ───── guion 3: composición, resistencia, usos ─────
const Composicion: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const a = interpolate(t, [it.at + 0.1, it.aAt + 0.6], [0, 92.5], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const b = t >= it.bAt ? interpolate(t, [it.bAt, it.bAt + 0.6], [0, 7.5], { extrapolateRight: "clamp" }) : 0;
  const cu = t >= it.cuAt ? sp(f, fps, it.cuAt, 12) : 0;
  const R = 100, L = 2 * Math.PI * R;
  return (
    <div style={{ position: "absolute", top: 1220, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 90}px)` }}>
      <Card style={{ width: 900, padding: "28px 34px", display: "flex", alignItems: "center", gap: 34 }}>
        <svg width={250} height={250} viewBox="0 0 250 250">
          <defs><linearGradient id="gS" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffffff" /><stop offset="1" stopColor="#9a9ea6" /></linearGradient></defs>
          <circle cx={125} cy={125} r={R} fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth={34} />
          <circle cx={125} cy={125} r={R} fill="none" stroke="url(#gS)" strokeWidth={34} strokeDasharray={`${(a / 100) * L} ${L}`} transform="rotate(-90 125 125)" />
          <circle cx={125} cy={125} r={R} fill="none" stroke="#c8773a" strokeWidth={34} strokeDasharray={`${(b / 100) * L} ${L}`} strokeDashoffset={-(92.5 / 100) * L} transform="rotate(-90 125 125)" />
          <text x={125} y={138} textAnchor="middle" fontFamily="PacoSerif, Georgia, serif" fontSize={52} fill="#fff">.925</text>
        </svg>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div style={{ width: 26, height: 26, borderRadius: 6, background: "linear-gradient(135deg,#fff,#9a9ea6)" }} />
            <div style={{ fontSize: 64, fontWeight: 900 }}>{a.toFixed(1)}%</div>
          </div>
          <div style={{ fontSize: 30, fontWeight: 800, color: "rgba(255,255,255,0.85)", marginLeft: 40 }}>plata pura</div>
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 18, opacity: t >= it.bAt ? 1 : 0.25 }}>
            <div style={{ width: 26, height: 26, borderRadius: 6, background: "#c8773a" }} />
            <div style={{ fontSize: 64, fontWeight: 900, color: "#f0a56a" }}>{b.toFixed(1)}%</div>
          </div>
          <div style={{ fontSize: 30, fontWeight: 800, color: "rgba(255,255,255,0.85)", marginLeft: 40, opacity: t >= it.bAt ? 1 : 0.25 }}>
            otros metales{cu > 0 ? <span style={{ color: "#f0a56a", display: "inline-block", transform: `scale(${cu})` }}> · cobre</span> : null}
          </div>
        </div>
      </Card>
    </div>
  );
};

const Dureza: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const p1 = t >= it.softAt ? sp(f, fps, it.softAt, 14) : 0;
  const p2 = t >= it.resAt ? sp(f, fps, it.resAt, 14) : 0;
  const Row: React.FC<{ label: string; tag: string; w: number; p: number; tone: string; tagTone: string }> = ({ label, tag, w, p, tone, tagTone }) => (
    <div style={{ marginTop: 20, opacity: 0.25 + 0.75 * Math.min(1, p * 2) }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <div style={{ fontSize: 36, fontWeight: 900 }}>{label}</div>
        <div style={{ fontSize: 28, fontWeight: 900, color: tagTone, transform: `scale(${p})` }}>{tag}</div>
      </div>
      <div style={{ marginTop: 10, height: 30, borderRadius: 15, background: "rgba(255,255,255,0.12)", overflow: "hidden" }}>
        <div style={{ width: `${w * p}%`, height: "100%", background: tone, borderRadius: 15 }} />
      </div>
    </div>
  );
  return (
    <div style={{ position: "absolute", top: 1220, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 90}px)` }}>
      <Card style={{ width: 900, padding: "26px 36px 32px" }}>
        <div style={{ fontSize: 24, fontWeight: 900, letterSpacing: 5, color: GOLD2 }}>RESISTENCIA</div>
        <Row label="Plata pura 100 %" tag="BLANDA · SE DEFORMA" w={32} p={p1} tone="linear-gradient(90deg,#d7d9de,#9a9ea6)" tagTone="#ff8a6b" />
        <Row label="Plata .925" tag="MÁS RESISTENTE ✓" w={92} p={p2} tone={GOLD_GRAD} tagTone={GOLD2} />
      </Card>
    </div>
  );
};

const Usos: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: 1260, left: 60, right: 60, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 20, opacity: o }}>
      {it.list.map((x: any, i: number) => {
        const p = t >= x.at ? sp(f, fps, x.at, 10) : 0;
        return (
          <div key={i} style={{ padding: "16px 30px", borderRadius: 40, background: i % 2 ? GLASS : GOLD_GRAD, border: `2px solid ${GOLD2}`, color: i % 2 ? "#fff" : INK,
            fontFamily: SANS, fontWeight: 900, fontSize: 40, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 60}px) scale(${0.6 + 0.4 * p})`,
            boxShadow: "0 14px 34px rgba(0,0,0,0.5)" }}>{x.label}</div>
        );
      })}
    </div>
  );
};

const ITEMS: Record<string, React.FC<{ it: Item }>> = {
  gancho: Gancho, encuesta: Encuesta, serie: Serie, azufre: Azufre, formula: Formula, experto: Experto, factores: Factores,
  comparar: Comparar, sello925: Sello925, chat: Chat, tachado: Tachado, proximo: Proximo, cierre: Cierre,
  consejo: Consejo, composicion: Composicion, dureza: Dureza, usos: Usos,
};

export const PacoPlata2: React.FC<Paco2Props> = (p) => {
  const { t } = useT();
  const cierre = p.items.find((x) => x.type === "cierre");
  const showSubs = !cierre || t < cierre.at;
  return (
    <AbsoluteFill style={{ background: INK }}>
      <Escenas scenes={p.scenes} />
      <Bokeh />
      <Vineta />
      {/* degradados para leer texto arriba y abajo */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0.55) 0%, transparent 32%, transparent 58%, rgba(0,0,0,0.6) 100%)", pointerEvents: "none" }} />
      {p.items.filter((x) => x.type !== "cierre").map((it, i) => {
        const C = ITEMS[it.type];
        return it.type in ITEMS && t >= it.at - 0.05 && t < it.until + 0.05 ? <C key={i} it={it} /> : null;
      })}
      {p.chapters.map((c, i) => (t >= c.at - 0.05 && t < c.until + 0.05 ? <Capitulo key={i} c={c} /> : null))}
      {showSubs ? <Subtitulos words={p.words} keys={p.keywords} /> : null}
      {p.scenes.slice(1).map((s, i) => <Destello key={"s" + i} at={s.at - 0.08} />)}
      {p.glints.map((g, i) => <Destello key={"g" + i} at={g} strong />)}
      {cierre && t >= cierre.at - 0.05 ? <Cierre it={cierre} /> : null}
      <MarcoMarca duration={p.duration} episode={p.episode} />
    </AbsoluteFill>
  );
};
