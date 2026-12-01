import React from "react";
import "@fontsource/anton/400.css";
import "@fontsource/outfit/500.css";
import "@fontsource/outfit/700.css";
import "@fontsource/outfit/800.css";
import { AbsoluteFill, CalculateMetadataFunction, Easing, Freeze, Img, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Yahir: estándar de edición (talking head en tienda de gorras). Vidrio ahumado + oro + acentos joviales.
// La imagen original no se toca (sin degradados, viñetas ni destellos): solo zoom/encuadre y gráficos encima.
export const Y = { cream: "#FFF6E6", gold: "#FFC83D", coral: "#FF6B5B", mint: "#5BE3B0", ink: "#14161E" };
const DISPLAY = "Anton, Impact, sans-serif";
const SANS = "Outfit, system-ui, sans-serif";

type Word = [number, number, string, number];
type Zoom = { t: number; s: number; x: number; y: number; ease: number }; // ease 0 = corte duro
type Widget =
  | { type: "chip"; t0: number; t1: number; text: string }
  | { type: "three"; t0: number; t1: number; marks: number[] }
  | { type: "tip"; t0: number; t1: number; n: string; title: string; items: { t: number; text: string }[] }
  | { type: "meter"; t0: number; t1: number; left: number; right: number; settle: number }
  | { type: "quality"; t0: number; t1: number }
  | { type: "chat"; t0: number; t1: number; q: string; a: string; ta: number }
  | { type: "recap"; t0: number; t1: number; rows: string[] }
  // fotos tipo instantánea: "stack" las va apilando; "cycle" muestra una a la vez (carrusel). ok=false -> ✗ coral, ok=true -> ✓ menta
  | { type: "photos"; t0: number; t1: number; mode: "stack" | "cycle"; ok: boolean; label: string; heart?: boolean; side: "l" | "r"; y: number; w: number;
      items: { src: string; t: number; fit?: "cover" | "contain"; bg?: string }[] };
export type YahirProps = { video: string; duration: number; clipDur: number; words: Word[]; zooms: Zoom[]; widgets: Widget[]; capY?: number };

export const calcYahir: CalculateMetadataFunction<YahirProps> = ({ props }) => ({ durationInFrames: Math.round(props.duration * 30) });

const glass: React.CSSProperties = {
  background: "linear-gradient(140deg, rgba(28,30,40,0.58), rgba(18,20,28,0.40))",
  backdropFilter: "blur(22px) saturate(150%)", WebkitBackdropFilter: "blur(22px) saturate(150%)",
  border: "2px solid rgba(255,255,255,0.28)", borderRadius: 40,
  boxShadow: "0 24px 60px rgba(0,0,0,0.28), inset 0 1.5px 0 rgba(255,255,255,0.35)",
};
const ease = Easing.bezier(0.45, 0, 0.2, 1);

const useIn = (t0: number, t1: number) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const t = f / fps;
  const a = spring({ frame: f - t0 * fps, fps, config: { damping: 13, stiffness: 170, mass: 0.8 } });
  const out = interpolate(t, [t1 - 0.22, t1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  return { t, a, out, f, fps };
};

const Check: React.FC<{ p: number; size?: number; color?: string }> = ({ p, size = 46, color = Y.mint }) => (
  <svg width={size} height={size} viewBox="0 0 48 48" style={{ flexShrink: 0 }}>
    <circle cx={24} cy={24} r={21} fill={color} opacity={0.18 + 0.82 * Math.min(1, p * 1.4)} />
    <path d="M14 25 l7 7 l13 -15" fill="none" stroke={Y.ink} strokeWidth={5.5} strokeLinecap="round" strokeLinejoin="round"
      strokeDasharray={40} strokeDashoffset={40 * (1 - Math.min(1, Math.max(0, p * 1.6 - 0.4)))} />
  </svg>
);

// ---------- cámara: zoom fluido sobre la toma original ----------
const camera = (zs: Zoom[], t: number) => {
  let i = 0;
  while (i + 1 < zs.length && zs[i + 1].t <= t) i++;
  const cur = zs[i], prev = zs[Math.max(0, i - 1)];
  const p = cur.ease > 0 && i > 0 ? ease(Math.min(1, Math.max(0, (t - cur.t) / cur.ease))) : 1;
  const lerp = (a: number, b: number) => a + (b - a) * p;
  // deriva lenta dentro de cada toma: la cámara "respira" hacia adelante
  let lastHard = 0; for (let k = 0; k <= i; k++) if (zs[k].ease === 0) lastHard = zs[k].t;
  const drift = 1 + Math.min(0.03, (t - lastHard) * 0.008);
  return { s: lerp(prev.s, cur.s) * drift, x: lerp(prev.x, cur.x), y: lerp(prev.y, cur.y) };
};

// ---------- subtítulos palabra por palabra ----------
const pages = (words: Word[]) => {
  const out: Word[][] = []; let cur: Word[] = [];
  words.forEach((w, k) => {
    cur.push(w);
    const end = /[.,?!]$/.test(w[2]) || cur.length >= 3 || (words[k + 1] && words[k + 1][0] - w[1] > 0.25);
    if (end) { out.push(cur); cur = []; }
  });
  if (cur.length) out.push(cur);
  return out;
};
const Captions: React.FC<{ words: Word[]; y: number; hideAfter: number }> = ({ words, y, hideAfter }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  if (t > hideAfter) return null;
  const pg = pages(words);
  const k = pg.findIndex((p, i) => t >= p[0][0] - 0.05 && t < (pg[i + 1] ? pg[i + 1][0][0] - 0.05 : p[p.length - 1][1] + 0.4));
  if (k < 0) return null;
  const p = pg[k];
  const a = spring({ frame: f - (p[0][0] - 0.05) * fps, fps, config: { damping: 14, stiffness: 220 } });
  const raw = p.map((w) => w[2].replace(/[.,?!]/g, "").toUpperCase());
  const len = raw.join(" ").length;
  const fs = len > 20 ? 78 : len > 14 ? 90 : 104;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center" }}>
      <div style={{ ...glass, borderRadius: 34, padding: "16px 34px 20px", display: "flex", gap: 20, maxWidth: 960,
        transform: `translateY(${(1 - a) * 40}px) scale(${0.85 + 0.15 * a})`, opacity: Math.min(1, a * 1.5) }}>
        {p.map((w, i) => {
          const on = t >= w[0] - 0.03;
          const act = on && (i === p.length - 1 || t < p[i + 1][0] - 0.03);
          const pop = spring({ frame: f - (w[0] - 0.03) * fps, fps, config: { damping: 10, stiffness: 300 } });
          return <span key={i} style={{ fontFamily: DISPLAY, fontSize: fs, lineHeight: 1.08, letterSpacing: 1.5, whiteSpace: "nowrap",
            color: act ? Y.gold : Y.cream, opacity: on ? 1 : 0.38, display: "inline-block",
            transform: `scale(${act ? 1 + 0.08 * Math.min(1, pop) : 1})`, textShadow: "0 4px 18px rgba(0,0,0,0.35)" }}>{raw[i]}</span>;
        })}
      </div>
    </div>
  );
};

// ---------- widgets ----------
const Card: React.FC<{ t0: number; t1: number; top?: number; children: (x: ReturnType<typeof useIn>) => React.ReactNode; w?: number }> = ({ t0, t1, top = 120, children, w = 900 }) => {
  const x = useIn(t0, t1);
  if (x.t < t0 - 0.05 || x.t > t1) return null;
  return (
    <div style={{ position: "absolute", top, left: (1080 - w) / 2, width: w, opacity: Math.min(1, x.a * 1.6) * x.out,
      transform: `translateY(${(1 - x.a) * -60 - (1 - x.out) * 30}px) scale(${0.9 + 0.1 * x.a}) rotate(${(1 - x.a) * -3}deg)` }}>
      {children(x)}
    </div>
  );
};
const Num: React.FC<{ n: string }> = ({ n }) => (
  <div style={{ width: 104, height: 104, borderRadius: 30, background: `linear-gradient(150deg, ${Y.gold}, #FFA62B)`, display: "flex",
    alignItems: "center", justifyContent: "center", fontFamily: DISPLAY, fontSize: 64, color: Y.ink, boxShadow: "0 10px 24px rgba(255,166,43,0.45)", flexShrink: 0 }}>{n}</div>
);

const W: React.FC<{ w: Widget }> = ({ w }) => {
  const { fps } = useVideoConfig();
  if (w.type === "chip") return (
    <Card t0={w.t0} t1={w.t1} w={940}>{() => (
      <div style={{ ...glass, borderRadius: 999, padding: "22px 34px", display: "flex", alignItems: "center", gap: 22 }}>
        <svg width={58} height={58} viewBox="0 0 48 48"><circle cx={24} cy={24} r={19} fill="none" stroke={Y.coral} strokeWidth={5} /><path d="M11 37 L37 11" stroke={Y.coral} strokeWidth={5} strokeLinecap="round" /></svg>
        <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 42, color: Y.cream, letterSpacing: 0.5, whiteSpace: "nowrap" }}>{w.text}</span>
      </div>)}</Card>
  );
  if (w.type === "three") return (
    <Card t0={w.t0} t1={w.t1} w={760}>{(x) => (
      <div style={{ ...glass, padding: "26px 40px 30px", display: "flex", alignItems: "center", gap: 34 }}>
        <div style={{ fontFamily: DISPLAY, fontSize: 230, lineHeight: 0.9, color: Y.gold, textShadow: "0 8px 30px rgba(255,200,61,0.45)",
          transform: `scale(${0.6 + 0.4 * x.a})` }}>3</div>
        <div>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 40, color: Y.cream, opacity: 0.85 }}>fíjate en estas</div>
          <div style={{ fontFamily: DISPLAY, fontSize: 92, color: Y.cream, lineHeight: 1 }}>COSAS</div>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 36, color: Y.gold, marginTop: 4 }}>antes de pagar</div>
          <div style={{ display: "flex", gap: 14, marginTop: 14 }}>
            {w.marks.map((m, i) => { const p = spring({ frame: x.f - m * fps, fps, config: { damping: 9, stiffness: 260 } });
              return <div key={i} style={{ width: 30, height: 30, borderRadius: 99, background: Y.gold, opacity: 0.25 + 0.75 * p, transform: `scale(${0.6 + 0.4 * p})` }} />; })}
          </div>
        </div>
      </div>)}</Card>
  );
  if (w.type === "tip") return (
    <Card t0={w.t0} t1={w.t1}>{(x) => (
      <div style={{ ...glass, padding: "28px 36px 30px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 26 }}>
          <Num n={w.n} />
          <div style={{ fontFamily: DISPLAY, fontSize: 104, color: Y.cream, letterSpacing: 2, lineHeight: 1 }}>{w.title}</div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "14px 16px", marginTop: 22 }}>
          {w.items.map((it, i) => { const p = spring({ frame: x.f - it.t * fps, fps, config: { damping: 12, stiffness: 240 } });
            if (x.t < it.t - 0.02) return null;
            return <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, background: "rgba(255,255,255,0.12)", border: "1.5px solid rgba(255,255,255,0.22)",
              borderRadius: 999, padding: "8px 24px 8px 10px", transform: `scale(${0.7 + 0.3 * p}) translateY(${(1 - p) * 16}px)`, opacity: Math.min(1, p * 1.5) }}>
              <Check p={p} /><span style={{ fontFamily: SANS, fontWeight: 700, fontSize: 40, color: Y.cream }}>{it.text}</span></div>; })}
        </div>
      </div>)}</Card>
  );
  if (w.type === "meter") return (
    <Card t0={w.t0} t1={w.t1}>{(x) => {
      const k = (t: number, d = 0.35) => ease(Math.min(1, Math.max(0, (x.t - t) / d)));
      const pos = 0.5 - 0.4 * k(w.left) + 0.8 * k(w.right, 0.5) - 0.4 * k(w.settle, 0.5);
      const ok = k(w.settle, 0.3);
      const col = ok > 0.5 ? Y.mint : pos < 0.35 || pos > 0.65 ? Y.coral : Y.gold;
      return (
        <div style={{ ...glass, padding: "28px 40px 34px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 26 }}>
            <Num n="03" />
            <div style={{ fontFamily: DISPLAY, fontSize: 104, color: Y.cream, letterSpacing: 2, lineHeight: 1 }}>AJUSTE</div>
          </div>
          <div style={{ position: "relative", height: 26, borderRadius: 99, marginTop: 40,
            background: `linear-gradient(90deg, ${Y.coral}, ${Y.gold} 35%, ${Y.mint} 50%, ${Y.gold} 65%, ${Y.coral})`, opacity: 0.9 }}>
            <div style={{ position: "absolute", top: -19, left: `calc(${pos * 100}% - 32px)`, width: 64, height: 64, borderRadius: 99, background: Y.cream,
              border: `8px solid ${col}`, boxShadow: "0 8px 20px rgba(0,0,0,0.3)" }} />
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 26, fontFamily: SANS, fontWeight: 800, fontSize: 34, letterSpacing: 2 }}>
            <span style={{ color: k(w.left) > 0 && !k(w.right) ? Y.coral : "rgba(255,246,230,0.6)" }}>APRETADA</span>
            <span style={{ color: Y.mint, opacity: ok, transform: `scale(${0.7 + 0.3 * ok})` }}>JUSTO ✓</span>
            <span style={{ color: k(w.right) > 0 && ok < 0.5 ? Y.coral : "rgba(255,246,230,0.6)" }}>FLOTANDO</span>
          </div>
        </div>);
    }}</Card>
  );
  if (w.type === "quality") return (
    <Card t0={w.t0} t1={w.t1} w={860}>{(x) => {
      const shine = interpolate(x.t, [w.t0 + 0.3, w.t0 + 1.1], [-30, 130], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      return (
        <div style={{ ...glass, padding: "28px 38px", display: "flex", alignItems: "center", gap: 30, overflow: "hidden", position: "relative" }}>
          <svg width={130} height={130} viewBox="0 0 64 64" style={{ transform: `rotate(${(1 - x.a) * -25 - 8}deg)`, flexShrink: 0 }}>
            <path d="M6 30 L30 6 H56 V32 L32 56 Z" fill={Y.gold} stroke={Y.ink} strokeWidth={2.5} strokeLinejoin="round" />
            <circle cx={46} cy={16} r={5} fill={Y.ink} />
            <path d="M22 33 l6 6 l12 -13" fill="none" stroke={Y.ink} strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <div>
            <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 38, color: Y.cream, opacity: 0.85 }}>cada gorra trae su</div>
            <div style={{ fontFamily: DISPLAY, fontSize: 96, lineHeight: 1.02, color: Y.gold }}>CALIDAD INDICADA</div>
          </div>
          <div style={{ position: "absolute", top: 0, bottom: 0, left: `${shine}%`, width: 120, transform: "skewX(-20deg)",
            background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.28), transparent)" }} />
        </div>);
    }}</Card>
  );
  if (w.type === "chat") return (
    <Card t0={w.t0} t1={w.t1} w={900}>{(x) => {
      const pa = spring({ frame: x.f - w.ta * fps, fps, config: { damping: 12, stiffness: 200 } });
      const typing = x.t < w.ta;
      const bubble = (side: "l" | "r"): React.CSSProperties => ({ ...glass, borderRadius: 40, padding: "22px 34px",
        [side === "l" ? "borderBottomLeftRadius" : "borderBottomRightRadius"]: 10, display: "inline-block" } as React.CSSProperties);
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div><div style={bubble("l")}><span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 50, color: Y.cream }}>{w.q}</span></div></div>
          <div style={{ textAlign: "right" }}>
            <div style={{ ...bubble("r"), background: `linear-gradient(150deg, ${Y.gold}, #FFA62B)`, border: "none",
              transform: `scale(${typing ? 0.9 + 0.1 * x.a : 0.85 + 0.15 * pa})`, transformOrigin: "right bottom" }}>
              {typing
                ? <div style={{ display: "flex", gap: 12, padding: "12px 6px" }}>{[0, 1, 2].map((i) => <div key={i} style={{ width: 20, height: 20, borderRadius: 99, background: Y.ink,
                  opacity: 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(x.t * 12 - i * 1.1)) }} />)}</div>
                : <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 50, color: Y.ink }}>{w.a}</span>}
            </div>
          </div>
        </div>);
    }}</Card>
  );
  if (w.type === "recap") return (
    <Card t0={w.t0} t1={w.t1} w={820} top={150}>{(x) => (
      <div style={{ ...glass, padding: "30px 40px 34px" }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 38, letterSpacing: 3, color: Y.gold }}>LA PRÓXIMA VEZ, REVISA</div>
        {w.rows.map((r, i) => { const p = spring({ frame: x.f - (w.t0 + 0.25 + i * 0.22) * fps, fps, config: { damping: 12, stiffness: 220 } });
          return <div key={i} style={{ display: "flex", alignItems: "center", gap: 20, marginTop: 18, opacity: Math.min(1, p * 1.5), transform: `translateX(${(1 - p) * -50}px)` }}>
            <Check p={p} size={62} /><span style={{ fontFamily: DISPLAY, fontSize: 84, color: Y.cream, letterSpacing: 2, lineHeight: 1 }}>{`0${i + 1}  ${r}`}</span></div>; })}
      </div>)}</Card>
  );
  if (w.type === "photos") return <Photos w={w} />;
  return null;
};

const Badge: React.FC<{ ok: boolean; p: number; heart?: boolean }> = ({ ok, p, heart }) => heart ? (
  <svg width={92} height={92} viewBox="0 0 48 48" style={{ transform: `scale(${0.4 + 0.6 * p}) rotate(${(1 - p) * 30}deg)` }}>
    <circle cx={24} cy={24} r={22} fill={Y.coral} stroke={Y.cream} strokeWidth={3} />
    <path d="M24 35 C14 28 11 23 11 19 C11 15 14 12.5 17.5 12.5 C20.5 12.5 22.5 14.5 24 17 C25.5 14.5 27.5 12.5 30.5 12.5 C34 12.5 37 15 37 19 C37 23 34 28 24 35 Z" fill={Y.cream} />
  </svg>
) : (
  <svg width={92} height={92} viewBox="0 0 48 48" style={{ transform: `scale(${0.4 + 0.6 * p}) rotate(${(1 - p) * -90}deg)` }}>
    <circle cx={24} cy={24} r={22} fill={ok ? Y.mint : Y.coral} stroke={Y.cream} strokeWidth={3} />
    {ok ? <path d="M14 25 l7 7 l13 -15" fill="none" stroke={Y.ink} strokeWidth={5.5} strokeLinecap="round" strokeLinejoin="round" />
      : <path d="M16 16 L32 32 M32 16 L16 32" stroke={Y.cream} strokeWidth={5.5} strokeLinecap="round" />}
  </svg>
);
const Photos: React.FC<{ w: Extract<Widget, { type: "photos" }> }> = ({ w }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  if (t < w.t0 - 0.05 || t > w.t1) return null;
  const out = interpolate(t, [w.t1 - 0.2, w.t1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const shown = w.items.map((it, i) => ({ ...it, i })).filter((it) => t >= it.t - 0.02);
  const vis = w.mode === "cycle" ? shown.slice(-2) : shown;
  const x0 = w.side === "r" ? 1080 - w.w - 22 : 22;
  const lastT = shown.length ? shown[shown.length - 1].t : w.t0;
  const pl = spring({ frame: f - (w.items[0].t + 0.15) * fps, fps, config: { damping: 12, stiffness: 220 } });
  const k = Math.min(1, spring({ frame: f - (lastT + 0.12) * fps, fps, config: { damping: 11, stiffness: 240 } }));
  return (
    <div style={{ position: "absolute", left: x0, top: w.y, width: w.w, opacity: out }}>
      {vis.map((it, j) => {
        const p = spring({ frame: f - it.t * fps, fps, config: { damping: 13, stiffness: 190, mass: 0.9 } });
        const leaving = w.mode === "cycle" && j < vis.length - 1;
        const pn = leaving ? spring({ frame: f - vis[j + 1].t * fps, fps, config: { damping: 14, stiffness: 200 } }) : 0;
        const rot = (it.i % 2 ? 1 : -1) * (3 + (it.i % 3)) * (w.side === "r" ? 1 : -1);
        const off = w.mode === "stack" ? it.i * 46 : 0;
        const dir = w.side === "r" ? 1 : -1;
        return (
          <div key={it.i} style={{ position: "absolute", left: 0, top: off, width: w.w, background: "#FBF8F2", padding: "16px 16px 22px", borderRadius: 18,
            boxShadow: "0 26px 60px rgba(0,0,0,0.38)", opacity: Math.min(1, p * 1.6) * (1 - pn),
            transform: `translateX(${(1 - p) * 420 * dir - pn * 380 * dir}px) rotate(${rot * (0.4 + 0.6 * p) - (1 - p) * 14 * dir}deg) scale(${0.9 + 0.1 * p})` }}>
            <div style={{ width: "100%", aspectRatio: "1 / 1", borderRadius: 10, overflow: "hidden", background: it.bg || "#fff" }}>
              <Img src={staticFile(it.src)} style={{ width: "100%", height: "100%", objectFit: it.fit || "cover" }} />
            </div>
          </div>);
      })}
      {w.label && <div style={{ position: "absolute", left: 0, right: 0, top: w.w + 40 + (w.mode === "stack" ? (shown.length - 1) * 46 : 0), display: "flex", justifyContent: "center",
        alignItems: "center", gap: 10, opacity: Math.min(1, pl * 1.4), transform: `translateY(${(1 - pl) * 20}px)` }}>
        <div style={{ ...glass, borderRadius: 999, padding: "10px 26px 10px 12px", display: "flex", alignItems: "center", gap: 10 }}>
          <div style={{ width: 56, height: 56, display: "flex", alignItems: "center", justifyContent: "center" }}><div style={{ transform: "scale(0.62)" }}><Badge ok={w.ok} p={k} /></div></div>
          <span style={{ fontFamily: DISPLAY, fontSize: 46, letterSpacing: 1.5, color: w.ok ? Y.mint : Y.cream, whiteSpace: "nowrap" }}>{w.label}</span>
        </div>
      </div>}
      <div style={{ position: "absolute", top: -30, [w.side === "r" ? "left" : "right"]: -26 }}><Badge ok={w.ok} p={k} heart={w.heart} /></div>
    </div>
  );
};

const Progress: React.FC<{ d: number }> = ({ d }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return <div style={{ position: "absolute", top: 46, left: 60, right: 60, height: 8, borderRadius: 99, background: "rgba(255,255,255,0.22)" }}>
    <div style={{ width: `${Math.min(100, (f / fps / d) * 100)}%`, height: "100%", borderRadius: 99, background: Y.gold, boxShadow: `0 0 14px ${Y.gold}` }} /></div>;
};

export const YahirShop: React.FC<YahirProps> = ({ video, duration, clipDur, words, zooms, widgets, capY = 1600 }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const t = f / fps;
  const c = camera(zooms, Math.min(t, clipDur - 0.04));
  const last = Math.floor(clipDur * fps) - 2;
  const vid = <OffthreadVideo src={staticFile(video)} muted transparent style={{ width: "100%", height: "100%", objectFit: "cover" }} />;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <AbsoluteFill style={{ transform: `scale(${Math.max(1, c.s)})`, transformOrigin: `${c.x}% ${c.y}%` }}>
        {f >= last ? <Freeze frame={last}>{vid}</Freeze> : vid}
      </AbsoluteFill>
      <Progress d={duration} />
      {widgets.map((w, i) => <W key={i} w={w} />)}
      <Captions words={words} y={capY} hideAfter={clipDur} />
    </AbsoluteFill>
  );
};
