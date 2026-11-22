import { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { C, Drift, Ground, Label, SATIN, type StationProps } from "../common";

const BASE = -2.9;

/** Six rounded bars that grow in sequence (anchored at the floor). */
function Bars({ heights, color, show, x }: { heights: number[]; color: string; show: boolean; x: number }) {
  const groups = useRef<(THREE.Group | null)[]>([]);
  const since = useRef<number | null>(null);
  useFrame((s) => {
    const t = s.clock.elapsedTime;
    if (show && since.current === null) since.current = t;
    if (!show) since.current = null;
    groups.current.forEach((g, i) => {
      if (!g) return;
      const el = since.current === null ? -1 : t - since.current - i * 0.08;
      const p = THREE.MathUtils.clamp(el / 0.55, 0, 1);
      const e = p === 0 ? 0 : 1 - Math.pow(1 - p, 3);
      const target = show ? e : 0;
      g.scale.y += (Math.max(target, 1e-3) - g.scale.y) * (show ? 1 : 0.25);
      g.visible = g.scale.y > 0.01;
    });
  });
  return (
    <group position={[x, BASE, 0]}>
      {heights.map((h, i) => (
        <group key={i} position={[(i - 2.5) * 0.52, 0, 0]} ref={(g) => void (groups.current[i] = g)} scale={[1, 0.001, 1]}>
          <RoundedBox args={[0.42, h, 0.42]} radius={0.07} smoothness={3} position={[0, h / 2, 0]}>
            <meshPhysicalMaterial color={color} {...SATIN} />
          </RoundedBox>
        </group>
      ))}
    </group>
  );
}

function Cloud() {
  return (
    <group>
      <mesh position={[0, 0.25, 0]}>
        <sphereGeometry args={[1, 64, 64]} />
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </mesh>
      <mesh position={[-1.05, -0.12, 0.05]}>
        <sphereGeometry args={[0.72, 64, 64]} />
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </mesh>
      <mesh position={[1.0, -0.06, 0.05]}>
        <sphereGeometry args={[0.8, 64, 64]} />
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </mesh>
      <RoundedBox args={[3.0, 0.95, 1.5]} radius={0.47} smoothness={6} position={[0, -0.38, 0]}>
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </RoundedBox>
    </group>
  );
}

function TokenStream() {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const N = 6;
  useFrame((s) => {
    const m = mesh.current;
    if (!m) return;
    const t = s.clock.elapsedTime * 0.22;
    for (let i = 0; i < N; i++) {
      const u = (t + i / N) % 1;
      const x = -3.6 + u * 3.0;
      tmp.position.set(x, 0.35 + Math.sin(u * Math.PI) * 0.35, 0.3);
      tmp.rotation.set(Math.PI / 2, 0, u * 4);
      const sc = Math.min(1, u / 0.12, (1 - u) / 0.18);
      tmp.scale.setScalar(Math.max(sc, 1e-3));
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={mesh} args={[undefined, undefined, N]}>
      <cylinderGeometry args={[0.2, 0.2, 0.06, 40]} />
      <meshPhysicalMaterial color={C.amber} {...SATIN} metalness={0.25} />
    </instancedMesh>
  );
}

function Server() {
  const clock = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (clock.current) clock.current.rotation.z = -s.clock.elapsedTime * 0.8;
  });
  return (
    <group>
      <RoundedBox args={[2.3, 2.5, 1.5]} radius={0.14} smoothness={4}>
        <meshPhysicalMaterial color={C.graphite} {...SATIN} />
      </RoundedBox>
      {[0.75, 0, -0.75].map((y) => (
        <group key={y} position={[0, y, 0.76]}>
          <RoundedBox args={[1.95, 0.6, 0.06]} radius={0.03}>
            <meshPhysicalMaterial color="#3b4659" {...SATIN} />
          </RoundedBox>
          {Array.from({ length: 7 }, (_, i) => (
            <mesh key={i} position={[0.15 + i * 0.11, 0, 0.035]}>
              <boxGeometry args={[0.045, 0.36, 0.01]} />
              <meshStandardMaterial color="#1c2330" roughness={0.6} />
            </mesh>
          ))}
          <mesh position={[-0.72, 0, 0.04]}>
            <sphereGeometry args={[0.045, 16, 16]} />
            <meshStandardMaterial color={C.green} emissive={C.green} emissiveIntensity={0.9} />
          </mesh>
          <mesh position={[-0.35, 0, 0.035]}>
            <boxGeometry args={[0.46, 0.07, 0.01]} />
            <meshStandardMaterial color="#c4cbd6" roughness={0.4} />
          </mesh>
        </group>
      ))}
      {/* hourly meter badge */}
      <group position={[1.5, 0.25, 0.6]}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.42, 0.42, 0.1, 48]} />
          <meshPhysicalMaterial color={C.white} {...SATIN} />
        </mesh>
        <mesh position={[0, 0, 0.051]}>
          <ringGeometry args={[0.36, 0.38, 48]} />
          <meshBasicMaterial color={C.blue} />
        </mesh>
        <group ref={clock} position={[0, 0, 0.06]}>
          <mesh position={[0, 0.13, 0]}>
            <boxGeometry args={[0.035, 0.26, 0.01]} />
            <meshBasicMaterial color={C.ink} />
          </mesh>
        </group>
        <mesh position={[0, 0, 0.065]}>
          <circleGeometry args={[0.035, 16]} />
          <meshBasicMaterial color={C.ink} />
        </mesh>
      </group>
    </group>
  );
}

/** API (pay per token: linear) vs renting GPUs (pay per hour: steps). */
export function DilemmaStation({ near, active, step }: StationProps) {
  return (
    <group>
      {/* API side */}
      <group position={[-4.4, 0, 0]}>
        <Drift amp={0.07} speed={0.55}>
          <group position={[0, 0.95, 0]}>
            <Cloud />
          </group>
        </Drift>
        <group position={[0, 0.6, 0]}>
          <TokenStream />
        </group>
        <Label size={0.78} color={C.amberInk} position={[0, 3.2, 0]}>
          API
        </Label>
        <Label size={0.32} font="body" color={C.muted} position={[0, 2.55, 0]}>
          pay per token
        </Label>
      </group>
      <Bars x={-4.4} heights={[0.3, 0.6, 0.9, 1.2, 1.5, 1.8]} color={C.amber} show={step >= 1} />

      {/* Rent side */}
      <group position={[4.4, 0, 0]}>
        <Drift amp={0.07} speed={0.5} phase={1.4}>
          <group position={[0, 0.85, 0]} rotation={[0, -0.32, 0]}>
            <Server />
          </group>
        </Drift>
        <Label size={0.78} color={C.blueInk} position={[0, 3.2, 0]}>
          Rent GPUs
        </Label>
        <Label size={0.32} font="body" color={C.muted} position={[0, 2.55, 0]}>
          pay per hour, whole nodes
        </Label>
      </group>
      <Bars x={4.4} heights={[0.6, 0.6, 1.2, 1.2, 1.8, 1.8]} color={C.blue} show={step >= 2} />

      <Label size={0.42} color={C.muted} position={[0, 0.6, 0]}>
        vs
      </Label>
      <Ground near={near} active={active} y={BASE - 0.01} scale={22} opacity={0.36} />
    </group>
  );
}
