import React from "react";
import { AbsoluteFill, Easing, interpolate, OffthreadVideo, staticFile } from "remotion";
import { BLUE, BLUE_SOFT, Float, Icon, springAt, useT } from "./MotoRokaServicio";
import {
  BookingCard, CalPath, Camera, Cta, DropPath, END, GearPath, GOLD, GREEN, HandPath, HandsCard, LastServiceCard, MedalPath,
  PartsCard, PriceCard, QualityCard, RED, RokaCard, StaffCard, TeamPill, WORDS, WrenchPath,
} from "./MotoRokaCalidad";

// Moto Roka · "¿en manos de cualquiera?" v2 (dic 2026). Mismos widgets de la v1 (el cliente los aprobó) +
//  · palabra clave gigante DETRÁS de la persona (matte u2net, misma cámara que el clip),
//  · subtítulos nuevos: Inter Display en minúsculas, palabra activa con píldora azul, claves en azul claro/oro,
//  · widgets tipo "centro de control" detrás de la persona (escenas 1 y 7) y notificaciones apiladas al cierre.
// Imagen y luz del clip intactas: solo zoom y gráficos.
const DISPLAY = "'Inter Display', Inter, sans-serif";

// ---------- palabras clave detrás de la persona ----------
// [desde, hasta, texto, color, top]
// 6º campo opcional: tamaño fijo alineado a la izquierda (escena del mecánico: que su cabeza no corte las letras)
const BEHIND: [number, number, string, string, number, number?][] = [
  [1.26, 2.2, "¿CUALQUIERA?", "white", 420],
  [2.28, 3.38, "TAMPOCO", RED, 410],
  [3.64, 5.5, "MOTO ROKA", "white", 440],
  [6.02, 7.36, "PROFESIONAL", BLUE_SOFT, 440],
  [10.26, 11.2, "CERTIFICADO", "white", 470, 100],
  [11.26, 13.6, "CAPACITADO", BLUE_SOFT, 470, 100],
  [15.2, 16.3, "ORIGINALES", "white", 420],
  [17.24, 18.12, "LIQUI MOLY", "white", 420],
  [20.58, 22.4, "$499", GOLD, 540],
  [26.02, 26.9, "CONFIANZA", BLUE_SOFT, 620],
  [30.4, 31.22, "BUENAS MANOS", "white", 420],
  [32.32, 33.7, "¿CUÁNTO?", GOLD, 380],
];

const BehindWord: React.FC = () => {
  const { t, frame, fps } = useT();
  const cur = BEHIND.find(([a, b]) => t >= a - 0.02 && t < b + 0.25);
  if (!cur) return null;
  const [a, b, text, color, top, fixed] = cur;
  const pin = springAt(frame, fps, a, 11);
  const out = interpolate(t, [b, b + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const size = fixed ?? Math.min(top >= 500 ? 280 : 200, 1010 / (text.length * 0.6));
  const drift = interpolate(t, [a, b + 0.25], [0, -18]);
  return (
    <div style={{
      position: "absolute", top, left: fixed ? 44 : 0, width: fixed ? undefined : 1080, textAlign: fixed ? "left" : "center", transformOrigin: fixed ? "0% 50%" : "50% 50%", fontFamily: DISPLAY, fontWeight: 900,
      fontSize: size, lineHeight: 1, letterSpacing: -size * 0.045, whiteSpace: "nowrap", color,
      opacity: Math.min(1, pin * 1.8) * (1 - out),
      transform: `translateY(${(1 - pin) * 60 + drift}px) scale(${0.9 + 0.1 * pin + out * 0.06})`,
      textShadow: "0 10px 40px rgba(0,0,0,0.45)",
    }}>{text}</div>
  );
};

// ---------- subtítulos nuevos ----------
const KEY = new Set(["cualquiera?", "tampoco.", "Moto", "Roka", "profesional,", "certificado", "capacitado", "originales", "Liqui", "Moly.",
  "Calidad,", "experiencia", "atención", "confianza.", "Agenda", "Fix", "&", "Shop,", "buenas", "manos.", "cuánto"]);
const PAGES: [number, number][] = (() => {
  const pages: [number, number][] = [];
  let start = 0;
  WORDS.forEach(([, end, w], i) => {
    const next = WORDS[i + 1];
    const pause = next ? next[0] - end > 0.25 : true;
    const len = WORDS.slice(start, i + 1).reduce((s, x) => s + x[2].length + 1, 0);
    if (/[.,:?…]$/.test(w) || pause || i - start === 3 || len > 22) {
      pages.push([start, i + 1]);
      start = i + 1;
    }
  });
  return pages;
})();

const Captions: React.FC<{ bottom: number }> = ({ bottom }) => {
  const { t, frame, fps } = useT();
  const pageIdx = PAGES.findIndex(([a, b], i) => {
    const nextStart = i + 1 < PAGES.length ? WORDS[PAGES[i + 1][0]][0] : 99;
    return t >= WORDS[a][0] - 0.05 && t < Math.min(WORDS[b - 1][1] + 0.35, nextStart - 0.05);
  });
  if (pageIdx < 0) return null;
  const [a, b] = PAGES[pageIdx];
  const pin = springAt(frame, fps, WORDS[a][0] - 0.05, 16);
  return (
    <div style={{
      position: "absolute", bottom, width: "100%", display: "flex", justifyContent: "center", flexWrap: "wrap",
      gap: "4px 6px", padding: "0 60px", boxSizing: "border-box",
      transform: `translateY(${(1 - pin) * 22}px)`, opacity: Math.min(1, pin * 2.2),
    }}>
      {WORDS.slice(a, b).map(([s, e, w], k) => {
        const nextS = a + k + 1 < b ? WORDS[a + k + 1][0] : e + 0.35;
        const active = t >= s && t < nextS;
        const on = active ? Math.min(1, (t - s) / 0.08) : 0;
        const said = t >= s;
        const isKey = KEY.has(w) || w.startsWith("$");
        const color = active || !said ? "white" : w.startsWith("$") ? GOLD : isKey ? "#b9c3ff" : "white";
        const lift = active ? springAt(frame, fps, s, 12) : 0;
        return (
          <span key={k} style={{
            position: "relative", display: "inline-block", padding: "4px 16px 10px", fontFamily: DISPLAY, fontWeight: 800,
            fontSize: 66, letterSpacing: -1.2, color, opacity: said ? 1 : 0.78,
            transform: `translateY(${-6 * lift}px)`,
            textShadow: active ? "none" : "0 2px 2px rgba(0,0,0,0.55), 0 6px 24px rgba(0,0,0,0.55)",
          }}>
            <span style={{
              position: "absolute", inset: 0, borderRadius: 20, background: `linear-gradient(180deg, #4459ff, ${BLUE})`,
              boxShadow: `0 10px 26px rgba(47,69,224,0.55), inset 0 1px 0 rgba(255,255,255,0.35)`,
              opacity: on, transform: `scale(${0.82 + 0.18 * on})`,
            }} />
            <span style={{ position: "relative" }}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

// ---------- widgets tipo "centro de control" (detrás de la persona) ----------
const tileBase: React.CSSProperties = {
  background: "linear-gradient(160deg, rgba(40,46,90,0.62), rgba(12,15,40,0.72))",
  backdropFilter: "blur(18px) saturate(1.4)", WebkitBackdropFilter: "blur(18px) saturate(1.4)",
  border: "1.5px solid rgba(255,255,255,0.16)", borderRadius: 46,
  boxShadow: "0 30px 60px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.22), 0 0 50px rgba(47,69,224,0.25)",
  color: "white", fontFamily: DISPLAY,
};

const Toggle: React.FC<{ at: number; color: string; children: React.ReactNode }> = ({ at, color, children }) => {
  const { t, frame, fps } = useT();
  const p = t >= at ? springAt(frame, fps, at, 10) : 0;
  return (
    <div style={{
      width: 104, height: 104, borderRadius: 52, display: "flex", alignItems: "center", justifyContent: "center",
      background: p > 0 ? color : "rgba(255,255,255,0.14)", transform: `scale(${1 + 0.12 * Math.sin(Math.PI * Math.min(1, p))})`,
      boxShadow: p > 0 ? `0 0 ${30 * p}px ${color}` : "none",
    }}>
      <svg viewBox="0 0 64 64" width={58} height={58}>{children}</svg>
    </div>
  );
};

const Pop: React.FC<{ at: number; out: number; x: number; y: number; delay?: number; children: React.ReactNode }> = ({ at, out, x, y, delay = 0, children }) => {
  const { t, frame, fps } = useT();
  const a = at + delay;
  if (t < a - 0.01 || t > out + 0.35) return null;
  const p = springAt(frame, fps, a, 12);
  const o = interpolate(t, [out, out + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bob = Math.sin(t * 1.6 + x) * 6;
  return (
    <div style={{
      position: "absolute", left: x, top: y, opacity: Math.min(1, p * 1.6) * (1 - o),
      transform: `translateY(${(1 - p) * 40 + bob}px) scale(${0.8 + 0.2 * p - o * 0.08})`,
    }}>{children}</div>
  );
};

const MotoPath = () => (
  <g fill="none" stroke="white" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="16" cy="42" r="9" /><circle cx="48" cy="42" r="9" /><path d="M16 42l10-14h12l10 14M30 28l-4-8h-6M38 28l4-6h6" />
  </g>
);
const ShieldPath = () => <path d="M32 8l20 8v14c0 13-9 22-20 26-11-4-20-13-20-26V16z M23 32l7 7 12-13" fill="none" stroke="white" strokeWidth="5" strokeLinejoin="round" strokeLinecap="round" />;
const CheckPath = () => <path d="M16 33l10 10 22-22" fill="none" stroke="white" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />;

const Slider: React.FC<{ level: number; label: React.ReactNode; h?: number }> = ({ level, label, h = 330 }) => (
  <div style={{ ...tileBase, width: 134, height: h, padding: 0, overflow: "hidden", position: "relative" }}>
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: `${level * 100}%`, background: `linear-gradient(180deg, #8d9aff, ${BLUE})`, boxShadow: "0 0 30px rgba(125,140,255,0.6)" }} />
    <div style={{ position: "absolute", bottom: 26, width: "100%", display: "flex", justifyContent: "center" }}>
      <svg viewBox="0 0 64 64" width={56} height={56}>{label}</svg>
    </div>
  </div>
);

// Escena 1: ¿manos de cualquiera? → la confianza baja; "nosotros tampoco" → todo se enciende
const ControlHook: React.FC = () => {
  const { t } = useT();
  const level = interpolate(t, [0.2, 1.3, 1.9, 2.3, 3.0], [0.62, 0.62, 0.12, 0.12, 0.92], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  return (
    <>
      <Pop at={0.3} out={3.3} x={34} y={540}>
        <div style={{ ...tileBase, padding: 22, display: "grid", gridTemplateColumns: "104px 104px", gap: 18 }}>
          <Toggle at={0.64} color={BLUE}><MotoPath /></Toggle>
          <Toggle at={2.4} color={GREEN}><WrenchPath /></Toggle>
          <Toggle at={2.6} color={BLUE}><DropPath /></Toggle>
          <Toggle at={2.8} color={GREEN}><ShieldPath /></Toggle>
        </div>
      </Pop>
      <Pop at={0.3} out={3.3} x={890} y={560} delay={0.15}>
        <Slider level={level} label={<HandPath />} />
      </Pop>
    </>
  );
};

// Escena 7: agenda en Moto Roka → toggles + "En buenas manos · Activado"
const ControlBooking: React.FC = () => {
  const { t, frame, fps } = useT();
  const on = t >= 30.4 ? springAt(frame, fps, 30.4, 10) : 0;
  const level = interpolate(t, [27.2, 30.6], [0.2, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  return (
    <>
      <Pop at={27.0} out={31.2} x={30} y={560}>
        <div style={{ ...tileBase, padding: 22, display: "grid", gridTemplateColumns: "104px 104px", gap: 18 }}>
          <Toggle at={27.46} color={BLUE}><CalPath /></Toggle>
          <Toggle at={27.9} color={GREEN}><MedalPath /></Toggle>
          <Toggle at={28.4} color={BLUE}><GearPath /></Toggle>
          <Toggle at={28.74} color={GREEN}><CheckPath /></Toggle>
        </div>
      </Pop>
      <Pop at={27.0} out={31.2} x={30} y={860} delay={0.2}>
        <div style={{ ...tileBase, width: 268, padding: "18px 20px", display: "flex", alignItems: "center", gap: 14, borderRadius: 40 }}>
          <div style={{ width: 70, height: 70, borderRadius: 35, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "center", background: on > 0 ? "#ffffff" : "rgba(255,255,255,0.14)", boxShadow: on > 0 ? `0 0 ${26 * on}px rgba(255,255,255,0.8)` : "none" }}>
            <svg viewBox="0 0 64 64" width={42} height={42}>{on > 0 ? <g transform="translate(0,0)"><path d="M20 52V30l-4-6c-1-2 2-4 3-2l3 4V14c0-3 4-3 4 0v10-13c0-3 4-3 4 0v13-11c0-3 4-3 4 0v11-8c0-3 4-3 4 0v20c0 8-4 14-10 14z" fill={BLUE} /></g> : <HandPath />}</svg>
          </div>
          <div style={{ lineHeight: 1.1 }}>
            <div style={{ fontSize: 28, fontWeight: 800 }}>En buenas manos</div>
            <div style={{ fontSize: 24, fontWeight: 600, color: on > 0 ? GREEN : "rgba(255,255,255,0.6)" }}>{on > 0 ? "Activado" : "Desactivado"}</div>
          </div>
        </div>
      </Pop>
      <Pop at={27.0} out={31.2} x={900} y={580} delay={0.1}>
        <Slider level={level} label={<MotoPath />} h={360} />
      </Pop>
    </>
  );
};

// ---------- notificaciones apiladas (cierre) ----------
const NOTES: [number, string, string][] = [
  [31.52, "Recordatorio de servicio", "¿Hace cuánto no le das servicio a tu moto?"],
  [32.72, "Moto Roka Fix & Shop", "Servicios desde $499"],
  [33.62, "Agenda tu servicio", "Tu moto, en buenas manos 🤝"],
];
const Notifications: React.FC = () => {
  const { t, frame, fps } = useT();
  if (t < NOTES[0][0] - 0.05) return null;
  return (
    <div style={{ position: "absolute", left: 80, top: 1000, width: 920, display: "flex", flexDirection: "column", gap: 16 }}>
      {NOTES.map(([at, title, body], i) => {
        if (t < at) return null;
        const p = springAt(frame, fps, at, 12);
        return (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 22, padding: "20px 26px", borderRadius: 34,
            background: "linear-gradient(180deg, rgba(255,255,255,0.86), rgba(236,238,248,0.78))",
            backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)",
            boxShadow: "0 18px 40px rgba(0,0,0,0.35), 0 0 34px rgba(255,255,255,0.35), inset 0 1px 0 white",
            opacity: Math.min(1, p * 1.7), transform: `translateY(${(1 - p) * -50}px) scale(${0.9 + 0.1 * p})`,
            fontFamily: DISPLAY, color: "#14162a",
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

export const MotoRokaCalidad2: React.FC = () => {
  const { t } = useT();
  return (
    <AbsoluteFill style={{ background: "black" }}>
      <Camera>
        <OffthreadVideo src={staticFile("roka2/plate.mp4")} muted style={{ width: "100%", height: "100%" }} />
      </Camera>

      {/* capa trasera: palabra clave y centro de control, tapados por la persona */}
      <BehindWord />
      <ControlHook />
      <ControlBooking />
      <Camera>
        <OffthreadVideo src={staticFile("roka2/matte.webm")} transparent muted style={{ width: "100%", height: "100%" }} />
      </Camera>

      {/* widgets de la v1 (sin cambios) */}
      <Float inAt={0.92} outAt={3.35} x={190} y={110} from="top"><HandsCard /></Float>
      <Float inAt={3.64} outAt={8.62} x={180} y={90} from="top" phase={0.6}><RokaCard /></Float>
      <Float inAt={9.78} outAt={13.7} x={40} y={110} from="left" phase={1.2}><StaffCard /></Float>
      <Float inAt={10.6} outAt={13.7} x={700} y={300} from="right" phase={2.0}><TeamPill /></Float>
      <Float inAt={14.52} outAt={18.1} x={190} y={100} from="top" phase={0.3}><PartsCard /></Float>
      <Float inAt={18.42} outAt={22.4} x={160} y={90} from="top" phase={0.9}><PriceCard /></Float>
      <Float inAt={22.48} outAt={26.9} x={160} y={1240} from="bottom" phase={1.5}><QualityCard /></Float>
      <Float inAt={26.78} outAt={31.2} x={180} y={100} from="top" phase={0.4}><BookingCard /></Float>
      <Float inAt={32.12} outAt={END + 1} x={200} y={110} from="top" phase={1.1}><LastServiceCard /></Float>
      <Notifications />
      <Float inAt={33.74} outAt={END + 1} x={230} y={1440} from="bottom" phase={0.8}><Cta /></Float>

      <Captions bottom={t >= 31.4 ? 250 : 270} />
    </AbsoluteFill>
  );
};
