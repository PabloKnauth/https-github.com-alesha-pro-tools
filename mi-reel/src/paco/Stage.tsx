// Escenario: fondo con bokeh y mesa (fondos negros / plateados, línea visual Paco Plata).
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

export type Theme = { bg0: string; bg1: string; bokeh: string; table0: string; table1: string; edge: string };

export const THEMES: Record<string, Theme> = {
  noche: { bg0: "#3a3a40", bg1: "#09090b", bokeh: "rgba(220,225,235,0.10)", table0: "#2a2a2e", table1: "#0d0d0f", edge: "rgba(255,255,255,0.22)" },
  plata: { bg0: "#f4f5f7", bg1: "#b9bcc3", bokeh: "rgba(255,255,255,0.45)", table0: "#d9dbe0", table1: "#9ea2aa", edge: "rgba(255,255,255,0.8)" },
};

const BOKEH = [
  [0.18, 0.12, 170], [0.82, 0.1, 210], [0.62, 0.25, 140], [0.12, 0.38, 230], [0.9, 0.42, 160],
  [0.4, 0.06, 120], [0.72, 0.55, 260], [0.25, 0.58, 150], [0.52, 0.42, 300], [0.05, 0.7, 120],
];

export const Stage: React.FC<{ theme?: Theme; tableTop?: number; children?: React.ReactNode }> = ({ theme = THEMES.noche, tableTop = 0.64, children }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse 90% 60% at 50% 38%, ${theme.bg0}, ${theme.bg1})`, overflow: "hidden" }}>
      {BOKEH.map(([x, y, r], i) => {
        const dx = Math.sin(f / 90 + i) * 14;
        const dy = Math.cos(f / 110 + i * 1.7) * 10;
        const o = interpolate(Math.sin(f / 70 + i * 2.1), [-1, 1], [0.55, 1]);
        return (
          <div key={i} style={{ position: "absolute", left: x * 1080 - r + dx, top: y * 1920 - r + dy, width: r * 2, height: r * 2, borderRadius: "50%",
            background: `radial-gradient(circle, ${theme.bokeh} 0%, ${theme.bokeh} 55%, transparent 72%)`, opacity: o, filter: "blur(3px)" }} />
        );
      })}
      <div style={{ position: "absolute", left: 0, right: 0, top: tableTop * 1920, bottom: 0, background: `linear-gradient(${theme.table0}, ${theme.table1})`,
        borderTop: `3px solid ${theme.edge}`, boxShadow: "0 -30px 80px rgba(0,0,0,0.35)" }} />
      {children}
    </AbsoluteFill>
  );
};
