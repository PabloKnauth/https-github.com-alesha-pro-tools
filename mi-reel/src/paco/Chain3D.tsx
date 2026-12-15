// Cadena de plata 3D con dije de corazón (Joyería Paco Plata).
// `tarnish` 0 = plata brillante, 1 = sulfuro negro. `spin` gira la pieza (radianes).
import { useThree } from "@react-three/fiber";
import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const SILVER = new THREE.Color("#eef0f4");
const BLACK = new THREE.Color("#17130f");

// Entorno de estudio calculado de forma síncrona (un useEffect llega tarde para el fotograma renderizado).
export const useStudioEnv = () => {
  const { gl, scene } = useThree();
  const env = useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const t = pm.fromScene(new RoomEnvironment(), 0.035).texture;
    pm.dispose();
    return t;
  }, [gl]);
  scene.environment = env;
  useEffect(() => () => env.dispose(), [env]);
  return env;
};

const heartShape = () => {
  const s = new THREE.Shape();
  s.moveTo(0, -1);
  s.bezierCurveTo(0.35, -0.62, 1.05, -0.32, 1.05, 0.28);
  s.bezierCurveTo(1.05, 0.78, 0.55, 1.02, 0.25, 0.86);
  s.bezierCurveTo(0.1, 0.78, 0.03, 0.66, 0, 0.56);
  s.bezierCurveTo(-0.03, 0.66, -0.1, 0.78, -0.25, 0.86);
  s.bezierCurveTo(-0.55, 1.02, -1.05, 0.78, -1.05, 0.28);
  s.bezierCurveTo(-1.05, -0.32, -0.35, -0.62, 0, -1);
  return s;
};

export const silverMat = (tarnish: number, env?: THREE.Texture) => {
  const t = Math.min(1, Math.max(0, tarnish));
  const m = new THREE.MeshStandardMaterial({ metalness: 1, roughness: 0.16 + 0.34 * t });
  m.color.copy(SILVER).lerp(BLACK, t);
  if (env) m.envMap = env;
  m.envMapIntensity = 1.25 - 0.55 * t;
  return m;
};

export const Chain3D: React.FC<{
  tarnish: number;
  spin?: number;
  tilt?: number;
  links?: number;
  heart?: boolean;
  y?: number;
  scale?: number;
}> = ({ tarnish, spin = 0, tilt = 0.55, links = 28, heart = true, y = 0, scale = 0.45 }) => {
  const env = useStudioEnv();
  const linkGeo = useMemo(() => new THREE.TorusGeometry(0.17, 0.045, 18, 40), []);
  const heartGeo = useMemo(() => {
    const g = new THREE.ExtrudeGeometry(heartShape(), {
      depth: 0.22,
      bevelEnabled: true,
      bevelThickness: 0.14,
      bevelSize: 0.12,
      bevelSegments: 10,
      curveSegments: 48,
    });
    g.center();
    return g;
  }, []);
  const mat = useMemo(() => silverMat(tarnish, env), [tarnish, env]);
  const A = 1.75;
  const B = 1.55;
  const items = useMemo(() => {
    const out: { p: THREE.Vector3; q: THREE.Quaternion }[] = [];
    for (let i = 0; i < links; i++) {
      const a = (i / links) * Math.PI * 2;
      const p = new THREE.Vector3(Math.cos(a) * A, 0, Math.sin(a) * B);
      const tan = new THREE.Vector3(-Math.sin(a) * A, 0, Math.cos(a) * B).normalize();
      const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), tan);
      const roll = new THREE.Quaternion().setFromAxisAngle(tan, i % 2 ? Math.PI / 2 : 0);
      out.push({ p, q: roll.multiply(q) });
    }
    return out;
  }, [links]);
  return (
    <group position={[0, y, 0]} scale={scale}>
      <group rotation={[tilt, 0, 0]}>
        <group rotation={[0, spin, 0]}>
          {items.map((it, i) => (
            <mesh key={i} geometry={linkGeo} material={mat} position={it.p} quaternion={it.q} scale={[1.45, 1, 1]} />
          ))}
        </group>
      </group>
      {heart ? (
        <group position={[0, -B * Math.sin(tilt) - 0.62, B * Math.cos(tilt) + 0.2]}>
          <mesh geometry={linkGeo} material={mat} position={[0, 0.5, 0]} rotation={[0, Math.PI / 2, 0]} scale={0.9} />
          <mesh geometry={heartGeo} material={mat} scale={0.36} position={[0, 0, 0]} rotation={[0, Math.sin(spin * 3) * 0.25, 0]} />
        </group>
      ) : null}
    </group>
  );
};
