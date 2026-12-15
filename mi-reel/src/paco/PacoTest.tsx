import { ThreeCanvas } from "@remotion/three";
import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Chain3D } from "./Chain3D";
import { Stage, THEMES } from "./Stage";

export const PacoTest: React.FC<{ theme?: string }> = ({ theme = "noche" }) => {
  const f = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const tarnish = interpolate(f, [0, 60, 120], [0, 1, 0], { extrapolateRight: "clamp" });
  return (
    <Stage theme={THEMES[theme]}>
      <ThreeCanvas width={width} height={height} camera={{ position: [0, 0.6, 7.5], fov: 34 }} gl={{ antialias: true }}>
        <ambientLight intensity={0.2} />
        <directionalLight position={[3, 5, 4]} intensity={1.4} />
        <Chain3D tarnish={tarnish} spin={f * 0.012} y={0.4} />
      </ThreeCanvas>
    </Stage>
  );
};
