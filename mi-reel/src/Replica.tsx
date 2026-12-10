import React from "react";
import { AbsoluteFill, CalculateMetadataFunction, continueRender, delayRender, Easing, Freeze, Img, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Plantilla genérica de la skill replicar-estilo: TODO el estilo viene medido de la referencia (estilo.json).
// Capas: video (con cámara) -> subtítulos "detrás" -> persona recortada (matte con alfa, misma cámara) -> subtítulos delante
// -> textos/gráficos -> destellos. Nada está fijo en el código: si la referencia no lo tiene, el estilo lo apaga.

export type RWord = { t0: number; t1: number; text: string; key?: boolean; alt?: boolean };
export type RPage = { t0: number; t1: number; lines: RWord[][]; size?: number; y?: number; ks?: number; ady?: number };
export type RZoom = { t: number; s: number; x: number; y: number; ease: number; curve?: "suave" | "rapida" | "lineal" | "rebote" };
export type RFont = { family: string; src?: string; weight?: number; style?: "normal" | "italic" };
export type RBox = { kind: "ninguna" | "solida" | "vidrio" | "barra" | "palabra"; color: string; radius: number; padX: number; padY: number; blur?: number; border?: string; shadow?: string };
export type RSub = {
  on: boolean; font: RFont; size: number; upper: boolean; tracking: number; lineH: number; gap: number;
  fill: string; hi: string | null; hiMode: "activa" | "clave" | "ninguno" | "barra" | "acumulada";
  dim: number; // opacidad de las palabras que aún no se dicen (1 = todas visibles; 0 = aparecen al decirse)
  stroke: { color: string; px: number } | null; shadow: { color: string; dx: number; dy: number; blur: number } | null;
  box: RBox; y: number; maxW: number; align: "center" | "left";
  enter: { kind: "corte" | "pop" | "crece" | "desliza" | "fundido" | "escritura" | "desenfoque"; frames: number; s0: number; dy0: number; bounce: boolean; blur0?: number };
  exit: { kind: "corte" | "desvanece"; frames: number };
  wordPop: number; wordEnter: "ninguna" | "pop" | "sube"; behind: boolean | "clave"; keyColor?: string; keyOpacity?: number; keyFit?: number; keyMaxW?: number; keyGrad?: string; keyGlow?: string; keyScale?: number;
  // tipografía de dos niveles: palabra clave con otra fuente/peso (keyFont) y acentos (alt) con una tercera (altFont)
  keyFont?: RFont; altFont?: RFont; keyTracking?: number;
  keyUpper?: boolean; altColor?: string; // claves en mayúsculas; color de los acentos (p. ej. menta de Yahir)
};
export type RText = { t0: number; t1: number; text: string; x: number; y: number; style?: Partial<RSub> };
// stickers (memes/fotos) que entran con rebote y salen encogiéndose; x/y = centro en fracción del cuadro, w en px
export type RSticker = { t0: number; t1: number; src: string; x: number; y: number; w: number; rot?: number; borde?: string };
// tabla de tier list (S/A/B/C) en vidrio ahumado pegada a un lado: cada fila se llena al decirla (foto + nombre) y
// la fila en foco se ilumina; `focos` vuelve a iluminar una fila después (p. ej. "vete a la segura con una ajustable")
export type RTierFila = { letra: string; color: string; t: number; label: string; img?: string };
export type RTier = { t0: number; t1: number; x: number; y: number; w: number; titulo?: string; sub?: string;
  filas: RTierFila[]; focos?: { t: number; t1: number; letra: string }[];
  compacto?: boolean }; // compacto: columna angosta (letra + foto, sin nombres) para no tapar a la persona
// tarjetas de llamada a la acción (anuncios): vidrio ahumado + icono dibujado (sin logos ajenos) + título y subtítulo
export type RCta = { t0: number; t1: number; x: number; y: number; w: number; icono: "chat" | "pin" | "envio" | "fecha" | "regalo" | "talla" | "check" | "estrella" | "corona";
  titulo: string; sub?: string; color: string; desde?: "izq" | "der" | "abajo" };
export type REstilo = {
  sub: RSub; flash?: { color: string; frames: number; opacity: number };
  grade?: string; vignette?: number; grain?: number; shake?: number; drift?: number; fonts?: RFont[];
};
export type ReplicaProps = {
  video: string; matte?: string; duration: number; clipDur: number; width?: number; height?: number;
  pages: RPage[]; zooms: RZoom[]; flashes: number[]; texts: RText[]; estilo: REstilo; stickers?: RSticker[]; tier?: RTier; ctas?: RCta[];
};

export const calcReplica: CalculateMetadataFunction<ReplicaProps> = ({ props }) => ({
  durationInFrames: Math.max(1, Math.round(props.duration * 30)), width: props.width ?? 1080, height: props.height ?? 1920,
});

// ---------- fuentes: cargadas desde public/ (las baja fuente.py) ----------
const loaded = new Set<string>();
const useFonts = (fonts: RFont[]) => {
  const [h] = React.useState(() => delayRender("fuentes"));
  React.useEffect(() => {
    const todo = fonts.filter((f) => f.src && !loaded.has(f.family + f.weight + f.style));
    Promise.all(todo.map((f) => new FontFace(f.family, `url(${staticFile(f.src!)})`, { weight: String(f.weight ?? 400), style: f.style ?? "normal" }).load()
      .then((ff) => { document.fonts.add(ff); loaded.add(f.family + f.weight + f.style); })))
      .then(() => continueRender(h)).catch((e) => { console.error(e); continueRender(h); });
  }, [fonts, h]);
};

// ---------- cámara ----------
const EASES = {
  suave: Easing.bezier(0.45, 0, 0.2, 1), rapida: Easing.bezier(0.2, 0.9, 0.1, 1), lineal: (x: number) => x,
  rebote: Easing.bezier(0.3, 1.45, 0.5, 1),
};
const camera = (zs: RZoom[], t: number, drift: number) => {
  if (!zs.length) return { s: 1, x: 50, y: 50 };
  let i = 0;
  while (i + 1 < zs.length && zs[i + 1].t <= t) i++;
  const cur = zs[i], prev = zs[Math.max(0, i - 1)];
  const e = EASES[cur.curve ?? "suave"];
  const p = cur.ease > 0 && i > 0 ? e(Math.min(1, Math.max(0, (t - cur.t) / cur.ease))) : 1;
  const lerp = (a: number, b: number) => a + (b - a) * p;
  let lastHard = 0; for (let k = 0; k <= i; k++) if (zs[k].ease === 0) lastHard = zs[k].t;
  const d = 1 + Math.min(drift * 4, (t - lastHard) * drift);
  return { s: lerp(prev.s, cur.s) * d, x: lerp(prev.x, cur.x), y: lerp(prev.y, cur.y) };
};
const noise = (t: number, seed: number) => Math.sin(t * 12.9898 + seed) * 0.5 + Math.sin(t * 7.233 + seed * 3.1) * 0.3 + Math.sin(t * 23.71 + seed * 1.7) * 0.2;

// ---------- subtítulos ----------
const textStyle = (s: RSub): React.CSSProperties => ({
  fontFamily: s.font.family, fontWeight: s.font.weight ?? 400, fontSize: s.size, lineHeight: s.lineH, letterSpacing: s.tracking,
  whiteSpace: "nowrap", display: "inline-block",
  WebkitTextStroke: s.stroke && s.stroke.px > 0 ? `${s.stroke.px * 2}px ${s.stroke.color}` : undefined,
  paintOrder: "stroke fill",
  textShadow: s.shadow ? `${s.shadow.dx}px ${s.shadow.dy}px ${s.shadow.blur}px ${s.shadow.color}` : undefined,
});
const boxStyle = (b: RBox): React.CSSProperties => b.kind === "ninguna" || b.kind === "palabra" ? {} : {
  background: b.color, borderRadius: b.radius, padding: `${b.padY}px ${b.padX}px`,
  backdropFilter: b.blur ? `blur(${b.blur}px) saturate(140%)` : undefined, WebkitBackdropFilter: b.blur ? `blur(${b.blur}px)` : undefined,
  border: b.border, boxShadow: b.shadow,
};

// layer: "atras" = solo palabras clave (detrás de la persona), "frente" = el resto; ambas capas conservan el mismo acomodo
const Page: React.FC<{ p: RPage; s: RSub; next?: RPage; W: number; H: number; layer?: "atras" | "frente" }> = ({ p, s, next, W, H, layer }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  const end = next ? Math.min(p.t1, next.t0) : p.t1;
  const fi = f - p.t0 * fps;
  const en = s.enter;
  const a = en.kind === "corte" ? 1 : en.bounce
    ? spring({ frame: fi, fps, config: { damping: 11, stiffness: 260 }, durationInFrames: Math.max(2, en.frames) })
    : interpolate(fi, [0, Math.max(1, en.frames)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASES.rapida });
  const ex = s.exit.kind === "desvanece" ? interpolate(f, [end * fps - s.exit.frames, end * fps], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  let tr = "", op = 1, clip: string | undefined, fil: string | undefined;
  if (en.kind === "pop" || en.kind === "crece") tr = `scale(${en.s0 + (1 - en.s0) * a})`;
  if (en.kind === "desliza") tr = `translateY(${(1 - a) * en.dy0}px)`;
  if (en.kind === "fundido" || en.kind === "pop" || en.kind === "crece" || en.kind === "desliza") op = Math.min(1, a * 1.6);
  if (en.kind === "escritura") clip = `inset(0 ${(1 - a) * 100}% 0 0)`;
  if (en.kind === "desenfoque") { tr = `scale(${en.s0 + (1 - en.s0) * a})`; op = Math.min(1, a * 1.4); fil = a < 0.999 ? `blur(${(1 - a) * (en.blur0 ?? 14)}px)` : undefined; }
  const all = p.lines.flat();
  const activeIdx = all.findIndex((w, i) => t >= w.t0 - 0.03 && (i === all.length - 1 || t < all[i + 1].t0 - 0.03));
  let k = -1;
  const lastKey = p.lines.reduce((m, ln, i) => (ln.some((x) => x.key) ? i : m), -1); // renglones después de la clave: se pueden bajar (ady) para no tapar la cara
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: s.y * H, transform: "translateY(-50%)", display: "flex", justifyContent: s.align === "left" ? "flex-start" : "center", paddingLeft: s.align === "left" ? 0.06 * W : 0 }}>
      <div style={{ ...boxStyle(s.box), maxWidth: Math.max(s.maxW, s.keyMaxW ?? 0) * W, transform: tr, opacity: op * ex, clipPath: clip, filter: fil, display: "flex", flexDirection: "column", alignItems: s.align === "left" ? "flex-start" : "center" }}>
        {p.lines.map((ln, li) => (
          <div key={li} style={{ transform: p.ady && lastKey >= 0 && li > lastKey ? `translateY(${p.ady}px)` : undefined, display: "flex", gap: ln.some((x) => x.key) ? s.gap * 3 : s.gap, justifyContent: "center", flexWrap: "nowrap" }}>
            {ln.map((w) => {
              k++;
              const kc = ln.filter((x) => x.key).reduce((n, x) => n + x.text.length + 1, -1); // letras de las claves del renglón
              const on = t >= w.t0 - 0.03;
              const act = k === activeIdx;
              const key = !!w.key;
              const wf = f - (w.t0 - 0.03) * fps;
              const pop = spring({ frame: wf, fps, config: { damping: 10, stiffness: 300 } });
              let color = s.fill;
              if (s.hi && ((s.hiMode === "activa" && act) || (s.hiMode === "acumulada" && on) || (s.hiMode === "clave" && key))) color = s.hi;
              if (key && s.keyColor) color = s.keyColor;
              if (w.alt && s.altColor) color = s.altColor;
              const sc = act && s.wordPop !== 1 ? 1 + (s.wordPop - 1) * Math.min(1, pop) : 1;
              let fz = s.size * (key && s.keyScale ? s.keyScale : 1); // tamaño real (no transform) para que el renglón ocupe su lugar
              if (key && s.keyFit) fz = Math.min(fz, ((s.keyMaxW ?? s.maxW) * W) / Math.max(1, kc * s.keyFit)); // clave gigante que cabe a lo ancho
              const hide = (layer === "atras" && !key) || (layer === "frente" && key);
              const wop = (on ? 1 : s.dim) * (key && s.keyOpacity !== undefined ? s.keyOpacity : 1);
              const wtr = s.wordEnter === "pop" && on ? `scale(${0.6 + 0.4 * Math.min(1.08, pop)})` : s.wordEnter === "sube" && on ? `translateY(${(1 - Math.min(1, pop)) * 0.25 * s.size}px)` : "";
              const txt = s.upper || (key && s.keyUpper) ? w.text.toUpperCase() : w.text;
              const bar = s.box.kind === "palabra" && (s.hiMode === "barra" ? act : true);
              const fnt = w.alt && s.altFont ? s.altFont : key && s.keyFont ? s.keyFont : null;
              const fst: React.CSSProperties = fnt ? { fontFamily: fnt.family, fontWeight: fnt.weight ?? 400, fontStyle: fnt.style ?? "normal", letterSpacing: key && s.keyTracking !== undefined ? s.keyTracking : s.tracking } : {};
              return (
                <span key={k} style={{ ...textStyle(s), ...fst, fontSize: fz, color, opacity: wop, visibility: hide ? "hidden" : undefined,
                  ...(key && s.keyOpacity !== undefined ? { textShadow: "none" } : {}),
                  // amarillo tornasol tipo mica de visor: degradado brillante con reflejo que corre sobre las letras
                  ...(key && s.keyGrad ? { backgroundImage: s.keyGrad, backgroundSize: "260% 100%", backgroundPosition: `${(110 - ((t * 18) % 160))}% 0`,
                    WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", WebkitTextFillColor: "transparent",
                    filter: s.keyGlow ? `drop-shadow(${s.keyGlow})` : undefined,
                    // el degradado se recorta a la caja de la letra: holgura arriba/abajo para que no se corten g, j, p, q, y ni acentos
                    padding: "0.12em 0.06em 0.26em", margin: "-0.12em -0.06em -0.26em" } : {}), transform: `${wtr} scale(${sc})`, transformOrigin: "50% 60%",
                  ...(bar ? { background: s.box.color, borderRadius: s.box.radius, padding: `${s.box.padY}px ${s.box.padX}px` } : {}) }}>{txt}</span>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
};

const Captions: React.FC<{ pages: RPage[]; s: RSub; layer?: "atras" | "frente" }> = ({ pages, s, layer }) => {
  const f = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = f / fps;
  const k = pages.findIndex((p, i) => t >= p.t0 && t < (pages[i + 1] ? Math.min(p.t1, pages[i + 1].t0) : p.t1));
  if (k < 0 || !s.on) return null;
  const p = pages[k];
  return <Page p={p} s={{ ...s, ...(p.size ? { size: p.size } : {}), ...(p.y !== undefined ? { y: p.y } : {}), ...(p.ks !== undefined ? { keyScale: p.ks } : {}) }} next={pages[k + 1]} W={width} H={height} layer={layer} />;
};

const Texts: React.FC<{ texts: RText[]; base: RSub }> = ({ texts, base }) => {
  const f = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = f / fps;
  return <>{texts.filter((x) => t >= x.t0 && t < x.t1).map((x, i) => {
    const s = { ...base, ...x.style, enter: { ...base.enter, ...(x.style?.enter ?? {}) } } as RSub;
    const pg: RPage = { t0: x.t0, t1: x.t1, lines: x.text.split("\n").map((l) => l.split(" ").map((w) => ({ t0: x.t0, t1: x.t1, text: w }))) };
    return <div key={i} style={{ position: "absolute", inset: 0, transform: `translateX(${(x.x - 0.5) * width}px)` }}>
      <Page p={pg} s={{ ...s, y: x.y, hiMode: "ninguno", dim: 1, wordPop: 1 }} W={width} H={height} />
    </div>;
  })}</>;
};

const Stickers: React.FC<{ items: RSticker[] }> = ({ items }) => {
  const f = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = f / fps;
  return <>{items.filter((x) => t >= x.t0 && t < x.t1).map((x, i) => {
    const a = spring({ frame: f - x.t0 * fps, fps, config: { damping: 9, stiffness: 220 } });
    const out = interpolate(t, [x.t1 - 0.2, x.t1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASES.suave });
    const wob = Math.sin((t - x.t0) * 5) * 1.5 * Math.exp(-(t - x.t0) * 1.5);
    return <div key={i} style={{ position: "absolute", left: x.x * width - x.w / 2, top: y0(x, height), width: x.w,
      transform: `scale(${a * out}) rotate(${(x.rot ?? 0) + wob}deg)`, transformOrigin: "50% 50%",
      border: `10px solid ${x.borde ?? "#FFFFFF"}`, borderRadius: 26, overflow: "hidden", lineHeight: 0,
      boxShadow: "0 18px 40px rgba(0,0,0,0.45), 0 0 0 3px rgba(0,0,0,0.12)", background: "#fff" }}>
      <Img src={staticFile(x.src)} style={{ width: "100%", display: "block" }} />
    </div>;
  })}</>;
};
const Tier: React.FC<{ T: RTier }> = ({ T }) => {
  const f = useCurrentFrame(); const { fps, width: VW } = useVideoConfig(); const t = f / fps;
  if (t < T.t0 - 0.1 || t > T.t1 + 0.6) return null;
  const inn = spring({ frame: f - T.t0 * fps, fps, config: { damping: 14, stiffness: 160 } });
  const out = interpolate(t, [T.t1, T.t1 + 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASES.suave });
  const lado = T.x + T.w / 2 > VW / 2 ? VW - T.x + 40 : -(T.w + T.x + 40); // sale por su lado
  const dx = (1 - inn) * lado + out * lado;
  const foco = (T.focos ?? []).find((z) => t >= z.t && t < z.t1)?.letra
    ?? [...T.filas].reverse().find((r, i, a) => t >= r.t && (i === 0 || t < a[i - 1].t) && t < r.t + 4.5)?.letra;
  const fila = T.compacto ? (T.w - 42) / 2 + 12 : T.w * 0.24;
  return <div style={{ position: "absolute", left: T.x, top: T.y, width: T.w, transform: `translateX(${dx}px)`,
    background: "rgba(14,14,16,0.62)", backdropFilter: "blur(14px)", WebkitBackdropFilter: "blur(14px)", borderRadius: 30,
    border: "1.5px solid rgba(255,255,255,0.16)", boxShadow: "0 20px 50px rgba(0,0,0,0.45)", padding: 16 }}>
    {T.titulo ? <div style={{ fontFamily: "Anton", fontSize: T.w * (T.compacto ? 0.2 : 0.15), color: "#FFC83D", lineHeight: 1, letterSpacing: 1,
      textAlign: "center", textShadow: "0 0 18px rgba(255,200,61,0.45)" }}>{T.titulo}</div> : null}
    {T.sub ? <div style={{ fontFamily: "Outfit", fontWeight: 800, fontSize: T.w * 0.068, color: "#FAFAF7", textAlign: "center",
      marginTop: 4, marginBottom: 10, lineHeight: 1.05 }}>{T.sub}</div> : null}
    {T.filas.map((r, i) => {
      const a = spring({ frame: f - r.t * fps, fps, config: { damping: 9, stiffness: 220 } });
      const on = foco === r.letra; const lleno = t >= r.t;
      const pulso = on ? 1 + 0.04 * Math.sin((t - r.t) * 6) * Math.exp(-Math.max(0, t - r.t) * 0.6) : 1;
      return <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, marginTop: i ? 10 : 0, height: fila,
        borderRadius: 18, padding: 6, background: on ? "rgba(255,255,255,0.10)" : "rgba(255,255,255,0.03)",
        boxShadow: on ? `0 0 0 3px ${r.color}, 0 0 26px ${r.color}88` : "none", transform: `scale(${on ? 1.04 * pulso : 1})`,
        opacity: lleno || t < r.t ? 1 : 0.6 }}>
        <div style={{ width: fila - 12, height: fila - 12, flex: "none", borderRadius: 14, background: r.color, display: "flex",
          alignItems: "center", justifyContent: "center", fontFamily: "Anton", fontSize: (fila - 12) * 0.68, color: "#141414", lineHeight: 1 }}>{r.letra}</div>
        {lleno ? <div style={{ display: "flex", alignItems: "center", gap: 10, transform: `scale(${a})`, transformOrigin: "0% 50%" }}>
          {r.img ? <Img src={staticFile(r.img)} style={{ width: fila - 12, height: fila - 12, borderRadius: 14, objectFit: "cover",
            border: "3px solid #FAFAF7", flex: "none" }} /> : null}
          {T.compacto ? null : <div style={{ fontFamily: "Outfit", fontWeight: 800, fontSize: T.w * 0.082, color: "#FAFAF7", lineHeight: 1.02 }}>{r.label}</div>}
        </div> : null}
      </div>;
    })}
  </div>;
};
const ICONOS: Record<RCta["icono"], string> = {
  chat: "M4 5h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H10l-5 4v-4H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zm4 6.5a1.4 1.4 0 1 0 0 .01zm4 0a1.4 1.4 0 1 0 0 .01zm4 0a1.4 1.4 0 1 0 0 .01z",
  pin: "M12 2a7 7 0 0 1 7 7c0 5-7 13-7 13S5 14 5 9a7 7 0 0 1 7-7zm0 4.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6z",
  envio: "M2 6h12v9h1.5V9H19l3 4v4h-2a2.5 2.5 0 0 1-5 0H9a2.5 2.5 0 0 1-5 0H2zm15 4.5V13h3.2l-1.9-2.5zM6.5 15.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4zm11 0a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",
  fecha: "M7 2h2v2h6V2h2v2h2a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2zM5 9v10h14V9zm2 2h4v4H7z",
  regalo: "M3 8h18v4H3zm1 5h7v8H4zm9 0h7v8h-7zM11 8h2v13h-2zM12 8C10 4 6 3.5 6 6c0 1.4 2 2 6 2zm0 0c2-4 6-4.5 6-2 0 1.4-2 2-6 2z",
  talla: "M3 8h18v8H3zm3 0v3m3-3v4m3-4v3m3-3v4m3-4v3",
  check: "M12 2a10 10 0 1 1 0 20 10 10 0 0 1 0-20zm-1.4 13.6 6.3-6.3-1.4-1.4-4.9 4.9-2.3-2.3-1.4 1.4z",
  corona: "M2.5 7.5l5 4.2L12 4l4.5 7.7 5-4.2L19.5 19h-15zM5 20.5h14V22H5z",
  estrella: "M12 2l2.9 6.6 7.1.6-5.4 4.7 1.6 7L12 17.3 5.8 20.9l1.6-7L2 9.2l7.1-.6z",
};
const Ctas: React.FC<{ items: RCta[] }> = ({ items }) => {
  const f = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = f / fps;
  return <>{items.filter((x) => t >= x.t0 - 0.05 && t < x.t1 + 0.3).map((x, i) => {
    const a = spring({ frame: f - x.t0 * fps, fps, config: { damping: 11, stiffness: 190 } });
    const out = interpolate(t, [x.t1, x.t1 + 0.28], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: EASES.suave });
    const d = x.desde ?? "abajo"; const k = (1 - a) + out;
    const tr = d === "izq" ? `translateX(${-k * (x.x * width + x.w)}px)` : d === "der" ? `translateX(${k * ((1 - x.x) * width + x.w)}px)` : `translateY(${k * 260}px)`;
    const ic = x.w * 0.14; const lat = x.icono === "talla"; // icono y relleno contenidos: la tarjeta mide ~0,235·w de alto (pilas sin encimarse)
    const pulso = 1 + 0.035 * Math.max(0, Math.sin((t - x.t0 - 0.5) * 6)) * Math.exp(-Math.max(0, t - x.t0 - 0.5) * 0.8);
    return <div key={i} style={{ position: "absolute", left: x.x * width, top: x.y * height, width: "max-content", minWidth: x.w, boxSizing: "border-box",
      transform: `translateX(-50%) ${tr} scale(${(0.85 + 0.15 * a) * pulso})`, opacity: Math.min(1, a * 1.4) * (1 - out), transformOrigin: "50% 50%",
      display: "flex", alignItems: "center", gap: x.w * 0.045, padding: `${x.w * 0.03}px ${x.w * 0.05}px`,
      background: "rgba(14,14,16,0.66)", backdropFilter: "blur(14px)", WebkitBackdropFilter: "blur(14px)", borderRadius: x.w * 0.09,
      border: `2px solid ${x.color}`, boxShadow: `0 18px 44px rgba(0,0,0,0.45), 0 0 26px ${x.color}55` }}>
      <div style={{ width: ic * 1.25, height: ic * 1.25, borderRadius: ic * 0.36, background: x.color, flex: "none", display: "flex",
        alignItems: "center", justifyContent: "center" }}>
        <svg viewBox="0 0 24 24" width={ic * 0.82} height={ic * 0.82}><path d={ICONOS[x.icono]} fill={lat ? "none" : "#141416"}
          stroke={lat ? "#141416" : "none"} strokeWidth={lat ? 2 : 0} fillRule="evenodd" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </div>
      <div style={{ display: "flex", flexDirection: "column", lineHeight: 1.02, minWidth: 0 }}>
        <span style={{ fontFamily: "Anton", fontSize: x.w * 0.086, color: "#FAFAF7", textTransform: "uppercase", letterSpacing: 0.5, whiteSpace: "nowrap" }}>{x.titulo}</span>
        {x.sub ? <span style={{ fontFamily: "Outfit", fontWeight: 600, fontSize: x.w * 0.054, color: x.color, marginTop: x.w * 0.012, whiteSpace: "nowrap" }}>{x.sub}</span> : null}
      </div>
    </div>;
  })}</>;
};
const y0 = (x: RSticker, H: number) => x.y * H - x.w * 0.5; // centro aproximado (la altura real depende de la imagen)

export const Replica: React.FC<ReplicaProps> = (P) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  const E = P.estilo;
  useFonts(React.useMemo(() => [E.sub.font, ...(E.sub.keyFont ? [E.sub.keyFont] : []), ...(E.sub.altFont ? [E.sub.altFont] : []), ...(E.fonts ?? [])], [E]));
  const cam = camera(P.zooms, t, E.drift ?? 0);
  const sh = E.shake ? { x: noise(t, 1) * E.shake, y: noise(t, 2) * E.shake } : { x: 0, y: 0 };
  const camStyle: React.CSSProperties = { transform: `translate(${sh.x}px, ${sh.y}px) scale(${cam.s})`, transformOrigin: `${cam.x}% ${cam.y}%` };
  const frozen = t > P.clipDur;
  const vid = (src: string, transparent?: boolean) => {
    const v = <OffthreadVideo src={staticFile(src)} transparent={transparent} muted={transparent} style={{ width: "100%", height: "100%", objectFit: "cover" }} />;
    return frozen ? <Freeze frame={Math.floor(P.clipDur * fps) - 1}>{v}</Freeze> : v;
  };
  const fl = E.flash && P.flashes.some((x) => t >= x && t < x + E.flash!.frames / fps)
    ? E.flash.opacity * (1 - (t - P.flashes.filter((x) => t >= x).slice(-1)[0]) * fps / E.flash.frames) : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "black", overflow: "hidden" }}>
      <AbsoluteFill style={{ ...camStyle, filter: E.grade }}>{vid(P.video, true)}</AbsoluteFill>
      {E.vignette ? <AbsoluteFill style={{ background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,${E.vignette}) 100%)` }} /> : null}
      {E.sub.behind && P.matte ? <Captions pages={P.pages} s={E.sub} layer={E.sub.behind === "clave" ? "atras" : undefined} /> : null}
      {E.sub.behind && P.matte ? <AbsoluteFill style={{ ...camStyle, filter: E.grade }}>{vid(P.matte, true)}</AbsoluteFill> : null}
      {E.sub.behind === "clave" && P.matte ? <Captions pages={P.pages} s={E.sub} layer="frente" /> : null}
      {!(E.sub.behind && P.matte) ? <Captions pages={P.pages} s={E.sub} /> : null}
      <Texts texts={P.texts} base={E.sub} />
      {P.tier ? <Tier T={P.tier} /> : null}
      {P.stickers?.length ? <Stickers items={P.stickers} /> : null}
      {P.ctas?.length ? <Ctas items={P.ctas} /> : null}
      {fl > 0 ? <AbsoluteFill style={{ background: E.flash!.color, opacity: fl }} /> : null}
      {E.grain ? <AbsoluteFill style={{ opacity: E.grain, mixBlendMode: "overlay",
        backgroundImage: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' seed='${f % 8}'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")` }} /> : null}
    </AbsoluteFill>
  );
};
