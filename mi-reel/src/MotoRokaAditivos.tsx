import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, staticFile } from "remotion";
import { BLUE, BLUE_SOFT, Float, glass, Icon, Kicker, springAt, useT } from "./MotoRokaServicio";
import { CheckRow, DropPath, GearPath, GOLD, GREEN, RED, WrenchPath } from "./MotoRokaCalidad";

// Moto Roka · "No le pongas cualquier aditivo a tu moto" (dic 2026). Sistema de la v2 de "¿en manos de cualquiera?":
// palabra clave detrás de la persona (matte), subtítulos Inter Display con píldora azul, vidrio azul de la marca,
// centro de control detrás de la persona, notificaciones apiladas, SFX de myinstants. Estructura para que se entienda:
// gancho → aditivo 1/4 … 4/4 (foto real de liqui-moly.com + función que él dice) → resumen → Moto Roka → pregunta.
const DISPLAY = "'Inter Display', Inter, sans-serif";
const DENSE = "rgba(10, 14, 40, 0.62)";
export const END_ADIT = 36.87;

export const WORDS_ADIT: [number, number, string][] = [
  [0.0, 0.58, "No"], [0.58, 0.74, "le"], [0.74, 1.02, "pongas"], [1.02, 1.24, "cualquier"], [1.24, 1.7, "aditivo"], [1.7, 1.78, "a"], [1.78, 1.88, "tu"],
  [1.88, 2.1, "moto"], [2.1, 2.66, "y"], [2.66, 2.76, "te"], [2.76, 3.02, "explico"], [3.02, 3.14, "el"], [3.14, 3.26, "por"], [3.26, 3.42, "qué."],
  [3.8, 4.06, "Primero"], [4.06, 4.46, "tenemos"], [4.46, 4.6, "el"], [4.6, 4.82, "Speed"], [4.82, 5.26, "Shooter,"], [5.34, 5.5, "que"], [5.5, 5.68, "ayuda"],
  [5.68, 5.78, "a"], [5.78, 5.96, "elevar"], [5.96, 6.04, "el"], [6.04, 6.46, "octanaje"], [6.46, 6.56, "de"], [6.56, 6.66, "la"], [6.66, 7.06, "gasolina."],
  [7.5, 7.7, "Después"], [7.7, 8.26, "está"], [8.26, 8.36, "el"], [8.36, 8.56, "Engine"], [8.56, 8.98, "Flush"], [8.98, 9.6, "diseñado"], [9.6, 9.78, "para"],
  [9.78, 10.08, "limpiar"], [10.08, 10.64, "internamente"], [10.64, 10.84, "el"], [10.84, 11.1, "motor"], [11.1, 11.26, "de"], [11.26, 11.4, "tu"], [11.4, 12.2, "motocicleta"],
  [12.2, 12.6, "antes"], [12.6, 12.78, "del"], [12.78, 12.94, "cambio"], [12.94, 13.06, "de"], [13.06, 13.28, "aceite."], [13.84, 14.12, "También"], [14.12, 14.36, "tenemos"],
  [14.36, 14.52, "el"], [14.52, 14.86, "Shooter"], [14.86, 14.96, "de"], [14.96, 15.14, "cuatro"], [15.14, 15.72, "tiempos,"], [15.86, 16.36, "sirve"], [16.36, 16.54, "para"],
  [16.54, 16.86, "limpiar"], [16.86, 16.96, "el"], [16.96, 17.24, "sistema"], [17.24, 17.38, "de"], [17.38, 17.9, "combustible,"], [18.12, 18.66, "incluyendo"], [18.66, 19.08, "tanque"],
  [19.08, 19.28, "e"], [19.28, 19.74, "inyectores."], [20.38, 20.54, "Y"], [20.54, 20.68, "este"], [20.68, 21.1, "pequeñín"], [21.1, 21.84, "es"], [21.84, 21.96, "el"],
  [21.96, 22.38, "MoS2,"], [22.66, 22.8, "es"], [22.8, 22.9, "un"], [22.9, 23.18, "aditivo"], [23.18, 23.64, "antifricción"], [23.64, 23.86, "para"], [23.86, 24.02, "tu"],
  [24.02, 24.3, "motor."], [24.86, 25.14, "Cada"], [25.14, 25.32, "uno"], [25.32, 25.52, "tiene"], [25.52, 25.64, "una"], [25.64, 25.84, "función"], [25.84, 26.38, "diferente"],
  [26.38, 26.62, "y"], [26.62, 26.94, "utilizar"], [26.94, 27.08, "el"], [27.08, 27.52, "adecuado"], [27.52, 27.96, "depende"], [27.96, 28.38, "mucho"], [28.38, 28.54, "de"],
  [28.54, 28.62, "lo"], [28.62, 28.7, "que"], [28.7, 29.08, "necesite"], [29.08, 29.24, "tu"], [29.24, 29.52, "moto."], [29.95, 30.0, "En"], [30.0, 30.22, "Moto"],
  [30.22, 30.56, "Roka"], [30.56, 30.76, "te"], [30.76, 31.1, "ayudamos"], [31.1, 31.2, "a"], [31.2, 31.5, "elegir"], [31.5, 31.62, "el"], [31.62, 32.04, "adecuado,"],
  [32.36, 32.44, "ven"], [32.44, 32.54, "a"], [32.54, 33.22, "conocernos."], [33.68, 33.88, "Y"], [33.88, 33.98, "ahora"], [33.98, 34.18, "dime,"], [34.54, 34.74, "¿cuál"],
  [34.74, 34.84, "de"], [34.84, 35.0, "estos"], [35.0, 35.46, "necesita"], [35.46, 35.64, "tu"], [35.64, 36.36, "motocicleta?"],
];

// ---------- productos (fotos y nombres oficiales de liqui-moly.com; la función es la que él dice) ----------
type Prod = { id: string; img: string; name: string; size: string; color: string; fn: string };
const PRODS: Prod[] = [
  { id: "speed", img: "lm/prod/speed.png", name: "Speed Shooter", size: "Motorbike · 80 ml", color: "#ff7a1a", fn: "Octanaje" },
  { id: "flush", img: "lm/prod/flush.png", name: "Engine Flush", size: "Motorbike · 80 ml", color: "#9aa3b5", fn: "Limpia el motor" },
  { id: "4t", img: "lm/prod/4t.png", name: "4T Shooter", size: "Motorbike · 80 ml", color: "#ff3b3b", fn: "Combustible" },
  { id: "mos2", img: "lm/prod/mos2.png", name: "MoS2 Shooter", size: "Motorbike · 20 ml", color: "#4aa8ff", fn: "Antifricción" },
];

// ---------- cámara ----------
const CUTS = [0, 3.633, 7.366, 13.533, 20.033, 24.633, 29.933, 33.533];
const PUNCHES: [number, number][] = [[1.24, 0.06], [4.6, 0.07], [8.36, 0.07], [14.52, 0.07], [21.96, 0.08], [27.08, 0.05], [30.0, 0.05], [34.54, 0.07]];
const Camera: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { t } = useT();
  const ci = CUTS.reduce((acc, c, i) => (t >= c ? i : acc), 0);
  const c0 = CUTS[ci], c1 = ci + 1 < CUTS.length ? CUTS[ci + 1] : END_ADIT;
  let z = 1 + 0.035 * Math.min(1, (t - c0) / (c1 - c0));
  for (const [tp, a] of PUNCHES) if (tp >= c0 && tp < c1 && t >= tp) z += a * Easing.out(Easing.cubic)(Math.min(1, (t - tp) / 0.2));
  return <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "50% 36%" }}>{children}</AbsoluteFill>;
};

// ---------- palabra clave detrás de la persona ----------
// [desde, hasta, texto, color, top, tamaño]. Cada texto va en el hueco libre de su escena (medido sobre el matte):
// debajo de la tarjeta (borde ≈480) y arriba de la cabeza, o arriba del todo ANTES de que entre la tarjeta. Nunca encimado a un widget.
const BEHIND: [number, number, string, string, number, number][] = [
  [1.24, 3.5, "ADITIVO", "white", 400, 210],          // tarjeta gancho termina ≈350, mosaicos desde 680, cabeza 775
  [4.6, 7.2, "SPEED", "#ff8a3a", 492, 160],           // cabeza 661
  [8.36, 9.42, "ENGINE FLUSH", "white", 190, 140],    // cabeza 490: arriba y antes de su tarjeta (entra 9.7)
  [14.52, 19.9, "4T SHOOTER", "#ff5a5a", 540, 168],   // cabeza 780
  [21.96, 22.5, "MoS2", "white", 340, 220],           // cabeza 586: arriba y antes de su tarjeta (entra 22.66)
  [27.08, 29.7, "EL ADECUADO", "white", 486, 150],    // resumen termina ≈440, cabeza 763
];
const BehindWord: React.FC = () => {
  const { t, frame, fps } = useT();
  const cur = BEHIND.find(([a, b]) => t >= a - 0.02 && t < b + 0.25);
  if (!cur) return null;
  const [a, b, text, color, top, size] = cur;
  const pin = springAt(frame, fps, a, 11);
  const out = interpolate(t, [b, b + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const drift = interpolate(t, [a, b + 0.25], [0, -18]);
  return (
    <div style={{
      position: "absolute", top, left: 0, width: 1080, textAlign: "center", fontFamily: DISPLAY, fontWeight: 900,
      fontSize: size, lineHeight: 1, letterSpacing: -size * 0.045, whiteSpace: "nowrap", color,
      opacity: Math.min(1, pin * 1.8) * (1 - out),
      transform: `translateY(${(1 - pin) * 60 + drift}px) scale(${0.9 + 0.1 * pin + out * 0.06})`,
      textShadow: "0 10px 40px rgba(0,0,0,0.45)",
    }}>{text}</div>
  );
};

// ---------- subtítulos (los de la v2) ----------
const KEY = new Set(["cualquier", "aditivo", "Speed", "Shooter,", "octanaje", "Engine", "Flush", "internamente", "aceite.", "Shooter", "cuatro", "tiempos,",
  "combustible,", "inyectores.", "MoS2,", "antifricción", "función", "diferente", "adecuado", "Moto", "Roka", "adecuado,", "conocernos.", "¿cuál"]);
const PAGES: [number, number][] = (() => {
  const pages: [number, number][] = [];
  let start = 0;
  WORDS_ADIT.forEach(([, end, w], i) => {
    const next = WORDS_ADIT[i + 1];
    const pause = next ? next[0] - end > 0.25 : true;
    const len = WORDS_ADIT.slice(start, i + 1).reduce((s, x) => s + x[2].length + 1, 0);
    if (/[.,:?…]$/.test(w) || pause || i - start === 3 || len > 22) {
      pages.push([start, i + 1]);
      start = i + 1;
    }
  });
  return pages;
})();
const Captions: React.FC<{ bottom: number }> = ({ bottom }) => {
  const { t, frame, fps } = useT();
  const W = WORDS_ADIT;
  const pageIdx = PAGES.findIndex(([a, b], i) => {
    const nextStart = i + 1 < PAGES.length ? W[PAGES[i + 1][0]][0] : 99;
    return t >= W[a][0] - 0.05 && t < Math.min(W[b - 1][1] + 0.35, nextStart - 0.05);
  });
  if (pageIdx < 0) return null;
  const [a, b] = PAGES[pageIdx];
  const pin = springAt(frame, fps, W[a][0] - 0.05, 16);
  return (
    <div style={{
      position: "absolute", bottom, width: "100%", display: "flex", justifyContent: "center", flexWrap: "wrap",
      gap: "4px 6px", padding: "0 60px", boxSizing: "border-box",
      transform: `translateY(${(1 - pin) * 22}px)`, opacity: Math.min(1, pin * 2.2),
    }}>
      {W.slice(a, b).map(([s, e, w], k) => {
        const nextS = a + k + 1 < b ? W[a + k + 1][0] : e + 0.35;
        const active = t >= s && t < nextS;
        const on = active ? Math.min(1, (t - s) / 0.08) : 0;
        const said = t >= s;
        const color = active || !said ? "white" : KEY.has(w) ? "#b9c3ff" : "white";
        const lift = active ? springAt(frame, fps, s, 12) : 0;
        return (
          <span key={k} style={{
            position: "relative", display: "inline-block", padding: "4px 16px 10px", fontFamily: DISPLAY, fontWeight: 800,
            fontSize: 66, letterSpacing: -1.2, color, opacity: said ? 1 : 0.78, transform: `translateY(${-6 * lift}px)`,
            textShadow: active ? "none" : "0 2px 2px rgba(0,0,0,0.55), 0 6px 24px rgba(0,0,0,0.55)",
          }}>
            <span style={{
              position: "absolute", inset: 0, borderRadius: 20, background: `linear-gradient(180deg, #4459ff, ${BLUE})`,
              boxShadow: "0 10px 26px rgba(47,69,224,0.55), inset 0 1px 0 rgba(255,255,255,0.35)",
              opacity: on, transform: `scale(${0.82 + 0.18 * on})`,
            }} />
            <span style={{ position: "relative" }}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

// ---------- gancho ----------
const HookCard: React.FC = () => {
  const { t, frame, fps } = useT();
  const st = t >= 0.74 ? springAt(frame, fps, 0.74, 13) : 0;
  const plan = t >= 2.66 ? springAt(frame, fps, 2.66, 12) : 0;
  return (
    <div style={{ ...glass, background: DENSE, padding: "26px 32px", width: 760 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
        <Icon bg={BLUE} size={92}><DropPath /></Icon>
        <div>
          <Kicker>ANTES DE ECHARLE ALGO A TU MOTO</Kicker>
          <div style={{ fontSize: 58, fontWeight: 900, lineHeight: 1.05 }}>¿Cualquier aditivo?</div>
        </div>
      </div>
      <div style={{ height: 92, display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 14 }}>
        {st > 0 && (
          <div style={{
            transform: `rotate(-6deg) scale(${interpolate(st, [0, 1], [2.2, 1])})`, opacity: Math.min(1, st * 3),
            border: `7px solid ${RED}`, borderRadius: 16, padding: "2px 22px", background: "rgba(10,14,40,0.9)",
            color: RED, fontWeight: 900, fontSize: 50, whiteSpace: "nowrap",
          }}>✗ NO</div>
        )}
        {plan > 0 && (
          <div style={{ display: "flex", alignItems: "center", gap: 12, opacity: Math.min(1, plan * 1.6), transform: `translateX(${(1 - plan) * 40}px)` }}>
            {PRODS.map((p, i) => (
              <Img key={p.id} src={staticFile(p.img)} style={{ height: 78, transform: `translateY(${Math.sin(t * 3 + i) * 3}px)`, filter: "drop-shadow(0 6px 10px rgba(0,0,0,0.5))" }} />
            ))}
            <div style={{ fontSize: 30, fontWeight: 900, lineHeight: 1.05, marginLeft: 6 }}>4 aditivos<br /><span style={{ color: BLUE_SOFT }}>4 funciones</span></div>
          </div>
        )}
      </div>
    </div>
  );
};

// ---------- tarjeta de producto (1 de 4 …) ----------
const ProductCard: React.FC<{ i: number; rows: [number, string, React.ReactNode][] }> = ({ i, rows }) => {
  const p = PRODS[i];
  const { t } = useT();
  return (
    <div style={{ ...glass, background: DENSE, padding: "22px 28px", width: 860, display: "flex", gap: 24, alignItems: "center", border: `2px solid ${p.color}55` }}>
      <div style={{ width: 190, height: 300, display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
        <div style={{ position: "absolute", width: 210, height: 210, borderRadius: 105, background: `radial-gradient(circle, ${p.color}66, transparent 70%)` }} />
        <Img src={staticFile(p.img)} style={{ maxHeight: 290, maxWidth: 190, position: "relative", transform: `rotate(${Math.sin(t * 1.4) * 3}deg)`, filter: "drop-shadow(0 16px 22px rgba(0,0,0,0.55))" }} />
      </div>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <Kicker color={p.color}>ADITIVO {i + 1} DE 4</Kicker>
          <div style={{ display: "flex", gap: 6 }}>
            {PRODS.map((_, k) => <div key={k} style={{ width: k === i ? 26 : 10, height: 10, borderRadius: 5, background: k <= i ? p.color : "rgba(255,255,255,0.25)" }} />)}
          </div>
        </div>
        <div style={{ fontSize: 64, fontWeight: 900, letterSpacing: -1.5, lineHeight: 1 }}>{p.name}</div>
        <div style={{ fontSize: 26, fontWeight: 700, opacity: 0.75, letterSpacing: 1 }}>LIQUI MOLY · {p.size}</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 6 }}>
          {rows.map(([at, label, icon]) => <CheckRow key={label} at={at} label={label} icon={icon} />)}
        </div>
      </div>
    </div>
  );
};

const OctPath = () => <path d="M14 46a20 20 0 1 1 36 0M32 44l10-16" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" />;
const TankPath = () => <g fill="none" stroke="white" strokeWidth="5" strokeLinejoin="round"><rect x="12" y="18" width="40" height="32" rx="8" /><path d="M22 18v-6h20v6M24 34h16" /></g>;
const SparkPath = () => <path d="M34 8L18 36h12l-4 20 18-30H32z" fill="white" />;

// ---------- resumen: cada uno, una función ----------
const RecapCard: React.FC = () => {
  const { t, frame, fps } = useT();
  const ats = [24.86, 25.14, 25.52, 25.84];
  const focus = t >= 27.08 ? Math.floor((t - 27.08) / 0.55) % 4 : -1;
  return (
    <div style={{ ...glass, background: DENSE, padding: "22px 24px", width: 900 }}>
      <Kicker>CADA UNO, UNA FUNCIÓN</Kicker>
      <div style={{ display: "flex", gap: 14, marginTop: 14 }}>
        {PRODS.map((p, i) => {
          const q = t >= ats[i] ? springAt(frame, fps, ats[i], 10) : 0;
          const f = focus === i;
          return (
            <div key={p.id} style={{
              flex: 1, borderRadius: 24, padding: "14px 8px 12px", textAlign: "center", background: f ? `${p.color}33` : "rgba(255,255,255,0.08)",
              border: `2px solid ${f ? p.color : "transparent"}`, opacity: Math.min(1, q * 1.5), transform: `translateY(${(1 - q) * 30}px) scale(${f ? 1.06 : 1})`,
            }}>
              <Img src={staticFile(p.img)} style={{ height: 150, filter: "drop-shadow(0 8px 12px rgba(0,0,0,0.5))" }} />
              <div style={{ fontSize: 24, fontWeight: 900, marginTop: 8, lineHeight: 1.05 }}>{p.name}</div>
              <div style={{ fontSize: 21, fontWeight: 700, color: p.color, marginTop: 4 }}>{p.fn}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ---------- centro de control detrás de la persona (gancho) ----------
const tileBase: React.CSSProperties = {
  background: "linear-gradient(160deg, rgba(40,46,90,0.62), rgba(12,15,40,0.72))",
  backdropFilter: "blur(18px) saturate(1.4)", WebkitBackdropFilter: "blur(18px) saturate(1.4)",
  border: "1.5px solid rgba(255,255,255,0.16)", borderRadius: 46,
  boxShadow: "0 30px 60px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.22), 0 0 50px rgba(47,69,224,0.25)", color: "white",
};
const Toggle: React.FC<{ at: number; color: string; children: React.ReactNode }> = ({ at, color, children }) => {
  const { t, frame, fps } = useT();
  const p = t >= at ? springAt(frame, fps, at, 10) : 0;
  return (
    <div style={{
      width: 100, height: 100, borderRadius: 50, display: "flex", alignItems: "center", justifyContent: "center",
      background: p > 0 ? color : "rgba(255,255,255,0.14)", transform: `scale(${1 + 0.12 * Math.sin(Math.PI * Math.min(1, p))})`,
      boxShadow: p > 0 ? `0 0 ${30 * p}px ${color}` : "none",
    }}><svg viewBox="0 0 64 64" width={56} height={56}>{children}</svg></div>
  );
};
const Pop: React.FC<{ at: number; out: number; x: number; y: number; delay?: number; children: React.ReactNode }> = ({ at, out, x, y, delay = 0, children }) => {
  const { t, frame, fps } = useT();
  const a = at + delay;
  if (t < a - 0.01 || t > out + 0.35) return null;
  const p = springAt(frame, fps, a, 12);
  const o = interpolate(t, [out, out + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: x, top: y, opacity: Math.min(1, p * 1.6) * (1 - o), transform: `translateY(${(1 - p) * 40 + Math.sin(t * 1.6 + x) * 6}px) scale(${0.8 + 0.2 * p - o * 0.08})` }}>{children}</div>
  );
};
const ControlHook: React.FC = () => {
  const { t } = useT();
  const level = interpolate(t, [0.2, 0.74, 1.4, 2.7, 3.3], [0.6, 0.6, 0.1, 0.1, 0.95], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  return (
    <>
      <Pop at={0.2} out={3.5} x={36} y={690}>
        <div style={{ ...tileBase, padding: 20, display: "grid", gridTemplateColumns: "100px 100px", gap: 16 }}>
          <Toggle at={2.76} color="#ff7a1a"><OctPath /></Toggle>
          <Toggle at={2.92} color="#7d8594"><GearPath /></Toggle>
          <Toggle at={3.08} color="#ff3b3b"><TankPath /></Toggle>
          <Toggle at={3.24} color="#4aa8ff"><SparkPath /></Toggle>
        </div>
      </Pop>
      <Pop at={0.2} out={3.5} x={900} y={690} delay={0.15}>
        <div style={{ ...tileBase, width: 130, height: 320, overflow: "hidden", position: "relative" }}>
          <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: `${level * 100}%`, background: level < 0.3 ? `linear-gradient(180deg, #ff8080, ${RED})` : `linear-gradient(180deg, #8d9aff, ${BLUE})` }} />
          <div style={{ position: "absolute", bottom: 24, width: "100%", display: "flex", justifyContent: "center" }}>
            <svg viewBox="0 0 64 64" width={54} height={54}><DropPath /></svg>
          </div>
        </div>
      </Pop>
    </>
  );
};

// ---------- notificaciones (Moto Roka) ----------
const NOTES: [number, string, string][] = [
  [30.0, "Moto Roka Fix & Shop", "Te ayudamos a elegir el aditivo adecuado"],
  [32.36, "Ven a conocernos 📍", "Centro de servicio oficial Liqui Moly"],
];
const Notifications: React.FC = () => {
  const { t, frame, fps } = useT();
  if (t < NOTES[0][0] - 0.05 || t > 33.5) return null;
  const o = interpolate(t, [33.2, 33.5], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 80, top: 1260, width: 920, display: "flex", flexDirection: "column", gap: 16, opacity: o }}>
      {NOTES.map(([at, title, body], i) => {
        if (t < at) return null;
        const p = springAt(frame, fps, at, 12);
        return (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 22, padding: "20px 26px", borderRadius: 34,
            background: "linear-gradient(180deg, rgba(255,255,255,0.88), rgba(236,238,248,0.8))",
            backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)",
            boxShadow: "0 18px 40px rgba(0,0,0,0.35), 0 0 34px rgba(255,255,255,0.35), inset 0 1px 0 white",
            opacity: Math.min(1, p * 1.7), transform: `translateY(${(1 - p) * -50}px) scale(${0.9 + 0.1 * p})`, fontFamily: DISPLAY, color: "#14162a",
          }}>
            <Icon bg={BLUE} size={78}><WrenchPath /></Icon>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                <span style={{ fontSize: 32, fontWeight: 800 }}>{title}</span>
                <span style={{ fontSize: 22, fontWeight: 600, color: "#7a7e99" }}>ahora</span>
              </div>
              <div style={{ fontSize: 30, fontWeight: 500, color: "#33364d", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{body}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

// ---------- pregunta final: encuesta ----------
const PollCard: React.FC = () => {
  const { t, frame, fps } = useT();
  const sel = t >= 35.0 ? Math.floor((t - 35.0) / 0.45) % 4 : -1;
  const cta = t >= 35.64 ? springAt(frame, fps, 35.64, 10) : 0;
  return (
    <div style={{ ...glass, background: DENSE, padding: "24px 28px", width: 860 }}>
      <Kicker color={GOLD}>TU TURNO</Kicker>
      <div style={{ fontSize: 52, fontWeight: 900, marginTop: 4 }}>¿Cuál necesita tu moto?</div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginTop: 16 }}>
        {PRODS.map((p, i) => {
          const on = sel === i;
          return (
            <div key={p.id} style={{
              display: "flex", alignItems: "center", gap: 14, padding: "10px 16px", borderRadius: 22,
              background: on ? `${p.color}40` : "rgba(255,255,255,0.08)", border: `2px solid ${on ? p.color : "rgba(255,255,255,0.12)"}`,
              transform: `scale(${on ? 1.04 : 1})`,
            }}>
              <Img src={staticFile(p.img)} style={{ height: 76 }} />
              <div style={{ flex: 1, fontSize: 28, fontWeight: 900 }}>{p.name}</div>
              <div style={{ width: 34, height: 34, borderRadius: 17, border: "3px solid white", background: on ? GREEN : "transparent" }} />
            </div>
          );
        })}
      </div>
      <div style={{ marginTop: 16, fontSize: 36, fontWeight: 900, textAlign: "center", opacity: cta, transform: `translateY(${(1 - cta) * 12}px)` }}>
        Déjalo en los comentarios 👇
      </div>
    </div>
  );
};

// subtítulos más abajo mientras están las notificaciones (1260–1516) para que no se encimen
const CaptionsAt: React.FC = () => {
  const { t } = useT();
  return <Captions bottom={t >= 29.9 && t < 33.55 ? 170 : 270} />;
};

export const MotoRokaAditivos: React.FC = () => (
  <AbsoluteFill style={{ background: "black" }}>
    <Camera>
      <OffthreadVideo src={staticFile("lm/plate_hd.mp4")} muted style={{ width: "100%", height: "100%" }} />
    </Camera>
    <BehindWord />
    <ControlHook />
    <Camera>
      <OffthreadVideo src={staticFile("lm/matte_hd.webm")} transparent muted style={{ width: "100%", height: "100%" }} />
    </Camera>

    <Float inAt={0.15} outAt={3.55} x={160} y={90} from="top"><HookCard /></Float>
    <Float inAt={4.6} outAt={7.3} x={110} y={80} from="top" phase={0.4}>
      <ProductCard i={0} rows={[[5.78, "Eleva el octanaje", <OctPath key="o" />]]} />
    </Float>
    <Float inAt={9.7} outAt={13.45} x={110} y={80} from="top" phase={0.9}>
      <ProductCard i={1} rows={[[9.78, "Limpia el motor por dentro", <GearPath key="g" />], [12.2, "Antes del cambio de aceite", <DropPath key="d" />]]} />
    </Float>
    <Float inAt={14.52} outAt={19.95} x={110} y={80} from="top" phase={1.3}>
      <ProductCard i={2} rows={[[16.54, "Limpia el combustible", <TankPath key="t" />], [18.12, "Tanque e inyectores", <WrenchPath key="w" />]]} />
    </Float>
    <Float inAt={22.66} outAt={24.55} x={110} y={80} from="top" phase={0.2}>
      <ProductCard i={3} rows={[[23.18, "Aditivo antifricción", <SparkPath key="s" />], [23.64, "Para tu motor", <GearPath key="g2" />]]} />
    </Float>
    <Float inAt={24.75} outAt={29.8} x={90} y={90} from="top" phase={0.7}><RecapCard /></Float>
    <Notifications />
    <Float inAt={33.75} outAt={END_ADIT + 1} x={110} y={90} from="top" phase={1.1}><PollCard /></Float>

    <CaptionsAt />
  </AbsoluteFill>
);
