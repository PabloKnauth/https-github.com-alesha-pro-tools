// Serie viral de Pablo Knauth (fórmula "producto absurdo"): poses 3D de Blender (sfx/pk_toy3d.py) animadas aquí
// con empuje de cámara, rebote, etiquetas tipo HUD, globos de diálogo, subtítulo de una palabra y tarjeta final.
import React from "react";
import { AbsoluteFill, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

declare global { interface Window { __pkFonts?: boolean } }
if (typeof window !== "undefined" && !window.__pkFonts) {
  window.__pkFonts = true;
  const h = delayRender("fuentes PK");
  new FontFace("PKSans", `url(${staticFile("pk/fonts/montserrat.woff2")})`, { weight: "100 900" }).load()
    .then((f) => { document.fonts.add(f); continueRender(h); }).catch(() => continueRender(h));
}

export type PKWord = { w: string; s: number; e: number };
// prod: foto recortada de un producto real pegada en la escena (plantilla rápida). ancla[i] = [u, v, ancho de 1 m] por cuadro
// (pk_toy3d.py "ancla"), w = ancho real del producto en m; sin ancla usa x, y (base, 0..1) y a (ancho en fracción de pantalla).
export type PKProd = { img: string; w?: number; ancla?: number[][]; x?: number; y?: number; a?: number; mov?: "entra" | "giro" | "flota" | "zoom"; brillo?: boolean };
export type PKShot = { img: string; seq?: string; n?: number; fps?: number; loop?: boolean; prod?: PKProd; s: number; e: number; z0?: number; z1?: number; x0?: number; x1?: number; y0?: number; y1?: number; sacude?: number; sub_y?: number };
export type PKHud = { text: string; s: number; e: number; x?: number; y?: number; sub?: string };
export type PKBubble = { text: string; s: number; e: number; x?: number; y?: number; cola?: "izq" | "der" };
export type PKTap = { s: number; x: number; y: number };
export type PKCta = { s: number; img: string; titulo: string; sub: string; boton: string; contain?: boolean };
export type PKProps = { duration: number; words: PKWord[]; shots: PKShot[]; huds: PKHud[]; bubbles: PKBubble[]; taps: PKTap[]; cta?: PKCta };

export const calcPK = ({ props }: { props: PKProps }) => ({ durationInFrames: Math.max(1, Math.round(props.duration * 30)) });

const AMARILLO = "#f7c12e";
const FONT = "PKSans, sans-serif";

const cuadro = (s: PKShot, t: number) => {
  const n = s.n ?? 1, i = Math.max(0, Math.floor((t - s.s) * (s.fps ?? 12) + 1e-6));
  if (!s.loop || n < 2) return Math.min(n - 1, i);
  const per = 2 * (n - 1), k = i % per; return k < n ? k : per - k;  // ida y vuelta
};

const Producto: React.FC<{ p: PKProd; t: number; t0: number; idx: number }> = ({ p, t, t0, idx }) => {
  const { fps } = useVideoConfig();
  const an = p.ancla?.[Math.min(idx, (p.ancla?.length ?? 1) - 1)];
  const u = an ? an[0] : p.x ?? 0.5, v = an ? an[1] : p.y ?? 0.8, a = an ? an[2] * (p.w ?? 0.3) : p.a ?? 0.6;
  const d = t - t0;
  let tr = "", op = 1;
  if (p.mov === "entra") { const k = spring({ frame: d * fps, fps, config: { damping: 9, stiffness: 160 } }); tr = `translateY(${(1 - k) * -120}%) scaleY(${0.9 + 0.1 * k})`; op = Math.min(1, d * 8); }
  else if (p.mov === "giro") tr = `perspective(1400px) rotateY(${Math.sin(d * 2.2) * 16}deg)`;
  else if (p.mov === "flota") tr = `translateY(${-4 - Math.sin(d * 3) * 3}%) rotate(${Math.sin(d * 2) * 2}deg)`;
  else if (p.mov === "zoom") tr = `scale(${1 + 0.12 * Math.min(1, d / 2)})`;
  const barrido = ((d * 0.7) % 1.6) * 100 - 30;
  return (
    <div style={{ position: "absolute", left: `${u * 100}%`, top: `${v * 100}%`, width: `${a * 100}%`, transform: "translate(-50%, -100%)", opacity: op }}>
      <div style={{ position: "absolute", left: "8%", right: "8%", bottom: "-3%", height: "9%", borderRadius: "50%", background: "rgba(0,0,0,0.45)", filter: "blur(14px)" }} />
      <div style={{ position: "relative", transform: tr, transformOrigin: "50% 100%" }}>
        <Img src={staticFile(p.img)} style={{ width: "100%", display: "block", filter: "drop-shadow(0 10px 18px rgba(0,0,0,0.35))" }} />
        {p.brillo !== false ? <div style={{ position: "absolute", inset: 0, WebkitMaskImage: `url(${staticFile(p.img)})`, WebkitMaskSize: "100% 100%",
          background: `linear-gradient(105deg, transparent ${barrido}%, rgba(255,255,255,0.55) ${barrido + 8}%, transparent ${barrido + 16}%)` }} /> : null}
      </div>
    </div>
  );
};

const Shot: React.FC<{ s: PKShot; t: number }> = ({ s, t }) => {
  const p = Math.min(1, Math.max(0, (t - s.s) / Math.max(0.01, s.e - s.s)));
  const ease = 1 - Math.pow(1 - p, 2);
  const z = (s.z0 ?? 1.0) + ((s.z1 ?? 1.08) - (s.z0 ?? 1.0)) * ease;
  const pop = 1 + 0.06 * Math.max(0, 1 - (t - s.s) / 0.18);  // golpe de entrada en cada corte
  const x = (s.x0 ?? 0) + ((s.x1 ?? 0) - (s.x0 ?? 0)) * ease, y = (s.y0 ?? 0) + ((s.y1 ?? 0) - (s.y0 ?? 0)) * ease;
  const sh = s.sacude ? Math.sin(t * 70) * s.sacude * 14 : 0;
  const idx = cuadro(s, t);
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translate(${x * 100 + sh}%, ${y * 100}%) scale(${z * pop})` }}>
        <Img src={staticFile(s.seq ? `${s.seq}/${String(idx).padStart(4, "0")}.png` : s.img)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        {s.prod ? <Producto p={s.prod} t={t} t0={s.s} idx={idx} /> : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Hud: React.FC<{ h: PKHud; t: number; fps: number }> = ({ h, t, fps }) => {
  const f = (t - h.s) * fps;
  const sc = spring({ frame: f, fps, config: { damping: 11, stiffness: 180 } });
  const out = interpolate(t, [h.e - 0.12, h.e], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: `${(h.x ?? 0.5) * 100}%`, top: `${(h.y ?? 0.3) * 100}%`,
      transform: `translate(-50%, -50%) scale(${sc * out})`, textAlign: "center" }}>
      <div style={{ background: "rgba(12,12,14,0.86)", border: `6px solid ${AMARILLO}`, borderRadius: 26, padding: "16px 38px",
        boxShadow: "0 14px 40px rgba(0,0,0,0.45)" }}>
        <div style={{ fontFamily: FONT, fontWeight: 900, fontSize: Math.min(92, Math.round(1250 / Math.max(1, h.text.length))), color: AMARILLO, lineHeight: 1, whiteSpace: "nowrap", letterSpacing: -1 }}>{h.text}</div>
        {h.sub ? <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 38, color: "#fff", marginTop: 8, whiteSpace: "nowrap", textTransform: "uppercase" }}>{h.sub}</div> : null}
      </div>
    </div>
  );
};

const Bubble: React.FC<{ b: PKBubble; t: number; fps: number }> = ({ b, t, fps }) => {
  const sc = spring({ frame: (t - b.s) * fps, fps, config: { damping: 10, stiffness: 200 } });
  const izq = (b.cola ?? "izq") === "izq";
  return (
    <div style={{ position: "absolute", left: `${(b.x ?? 0.5) * 100}%`, top: `${(b.y ?? 0.16) * 100}%`, transform: `translate(-50%, -50%) scale(${sc})`,
      transformOrigin: izq ? "20% 100%" : "80% 100%" }}>
      <div style={{ position: "relative", background: "#fff", borderRadius: 40, padding: "26px 40px", maxWidth: 760,
        fontFamily: FONT, fontWeight: 800, fontSize: 56, color: "#111", textAlign: "center", lineHeight: 1.1, boxShadow: "0 12px 30px rgba(0,0,0,0.35)" }}>
        {b.text}
        <div style={{ position: "absolute", bottom: -30, [izq ? "left" : "right"]: 70, width: 0, height: 0,
          borderLeft: "26px solid transparent", borderRight: "26px solid transparent", borderTop: "34px solid #fff" }} />
      </div>
    </div>
  );
};

const Tap: React.FC<{ k: PKTap; t: number }> = ({ k, t }) => {
  const d = t - k.s; if (d < 0 || d > 0.6) return null;
  const r = 40 + d * 360, o = 1 - d / 0.6;
  return <div style={{ position: "absolute", left: `${k.x * 100}%`, top: `${k.y * 100}%`, width: r * 2, height: r * 2, marginLeft: -r, marginTop: -r,
    borderRadius: "50%", border: `10px solid rgba(255,255,255,${o})`, boxShadow: `0 0 30px rgba(247,193,46,${o})` }} />;
};

const Cta: React.FC<{ c: PKCta; t: number; fps: number }> = ({ c, t, fps }) => {
  const sc = spring({ frame: (t - c.s) * fps, fps, config: { damping: 12, stiffness: 140 } });
  const pulso = 1 + 0.05 * Math.sin((t - c.s) * 9);
  return (
    <AbsoluteFill style={{ background: `rgba(10,10,12,${0.55 * Math.min(1, sc)})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ transform: `scale(${sc})`, width: 760, background: "#141416", borderRadius: 56, padding: "56px 48px", textAlign: "center",
        border: `6px solid ${AMARILLO}`, boxShadow: "0 30px 80px rgba(0,0,0,0.6)" }}>
        <Img src={staticFile(c.img)} style={{ width: 520, height: 520, objectFit: c.contain ? "contain" : "cover", borderRadius: 36, background: c.contain ? "#fff" : undefined, padding: c.contain ? 24 : 0, boxSizing: "border-box" }} />
        <div style={{ fontFamily: FONT, fontWeight: 900, fontSize: 62, color: "#fff", marginTop: 34, lineHeight: 1.05 }}>{c.titulo}</div>
        <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 36, color: "#bbb", marginTop: 12 }}>{c.sub}</div>
        <div style={{ display: "inline-block", marginTop: 36, background: AMARILLO, color: "#111", borderRadius: 999, padding: "22px 70px",
          fontFamily: FONT, fontWeight: 900, fontSize: 64, transform: `scale(${pulso})` }}>🔗 {c.boton}</div>
      </div>
    </AbsoluteFill>
  );
};

export const PKViral: React.FC<PKProps> = (p) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const shot = [...p.shots].reverse().find((s) => t >= s.s) ?? p.shots[0];
  const w = p.words.find((x) => t >= x.s && t < (x.e + 0.08)) ;
  const enCta = p.cta && t >= p.cta.s;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {shot ? <Shot s={shot} t={t} /> : null}
      {p.taps.map((k, i) => <Tap key={i} k={k} t={t} />)}
      {p.huds.filter((h) => t >= h.s && t < h.e).map((h, i) => <Hud key={i} h={h} t={t} fps={fps} />)}
      {p.bubbles.filter((b) => t >= b.s && t < b.e).map((b, i) => <Bubble key={i} b={b} t={t} fps={fps} />)}
      {p.cta && enCta ? <Cta c={p.cta} t={t} fps={fps} /> : null}
      {w ? (
        <div style={{ position: "absolute", left: 0, right: 0, top: enCta ? "86%" : `${(shot?.sub_y ?? 0.7) * 100}%`, textAlign: "center",
          transform: `scale(${1 + 0.12 * Math.max(0, 1 - (t - w.s) / 0.1)})` }}>
          <span style={{ fontFamily: FONT, fontWeight: 900, fontSize: 88, color: "#fff", WebkitTextStroke: "14px #000", paintOrder: "stroke fill",
            textShadow: "0 6px 18px rgba(0,0,0,0.5)", letterSpacing: -1 }}>{w.w.replace(/[.,;:]+$/, "")}</span>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
