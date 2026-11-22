import { useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { easing } from "maath";
import { Appear, C, Ground, Label, METAL, SATIN, type StationProps } from "../common";

/** A GPU card seen from the front: shroud, two fans, status strip (orange = hot, green = efficient). */
function GpuCard({ hot }: { hot: boolean }) {
  const fans = useRef<(THREE.Group | null)[]>([]);
  useFrame((_, dt) => {
    fans.current.forEach((f) => f && (f.rotation.z -= dt * (hot ? 7 : 1.8)));
  });
  const accent = hot ? "#fb8a3c" : C.green;
  return (
    <group>
      <RoundedBox args={[1.0, 0.84, 0.16]} radius={0.05} smoothness={3}>
        <meshPhysicalMaterial color="#323c4d" {...SATIN} />
      </RoundedBox>
      {[-0.23, 0.23].map((x, i) => (
        <group key={x} position={[x, 0.04, 0.085]}>
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.2, 0.2, 0.02, 40]} />
            <meshStandardMaterial color="#141a23" roughness={0.6} />
          </mesh>
          <group ref={(g) => void (fans.current[i] = g)} position={[0, 0, 0.012]}>
            {[0, 1, 2, 3, 4].map((b) => (
              <mesh key={b} rotation={[0, 0, (b / 5) * Math.PI * 2]} position={[0, 0, 0]}>
                <boxGeometry args={[0.035, 0.34, 0.01]} />
                <meshStandardMaterial color="#5b6576" roughness={0.5} />
              </mesh>
            ))}
            <mesh rotation={[Math.PI / 2, 0, 0]}>
              <cylinderGeometry args={[0.06, 0.06, 0.02, 24]} />
              <meshStandardMaterial color={C.silver} {...METAL} />
            </mesh>
          </group>
        </group>
      ))}
      <mesh position={[0, -0.34, 0.085]}>
        <boxGeometry args={[0.86, 0.05, 0.01]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.9} />
      </mesh>
    </group>
  );
}

function Node({ cards, hot, y = 0 }: { cards: number; hot: boolean; y?: number }) {
  const w = cards === 4 ? 4.85 : 2.65;
  return (
    <group position={[0, y, 0]}>
      <RoundedBox args={[w, 1.12, 1.6]} radius={0.08} smoothness={4}>
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </RoundedBox>
      {Array.from({ length: cards }, (_, i) => (
        <group key={i} position={[(i - (cards - 1) / 2) * 1.12, 0, 0.82]}>
          <GpuCard hot={hot} />
        </group>
      ))}
    </group>
  );
}

function CloudShape() {
  const mat = { color: "#a9b4c4", roughness: 0.85, metalness: 0 } as const;
  return (
    <group>
      <mesh position={[0, 0.3, 0]}>
        <sphereGeometry args={[1.15, 64, 64]} />
        <meshStandardMaterial {...mat} />
      </mesh>
      <mesh position={[-1.2, -0.1, 0.05]}>
        <sphereGeometry args={[0.85, 64, 64]} />
        <meshStandardMaterial {...mat} />
      </mesh>
      <mesh position={[1.15, -0.05, 0.05]}>
        <sphereGeometry args={[0.92, 64, 64]} />
        <meshStandardMaterial {...mat} />
      </mesh>
      <RoundedBox args={[3.5, 1.1, 1.7]} radius={0.54} smoothness={6} position={[0, -0.42, 0]}>
        <meshStandardMaterial {...mat} />
      </RoundedBox>
    </group>
  );
}

export function EsgStation({ near, active, step }: StationProps) {
  const after = step >= 1;
  const cloud = useRef<THREE.Group>(null);
  useFrame((s, dt) => {
    if (!near) return;
    if (cloud.current) {
      const k = after ? 0.42 : 1;
      easing.damp3(cloud.current.scale, [k, k, k], 0.55, dt);
      easing.damp(cloud.current.position, "y", (after ? 2.2 : 3.1) + Math.sin(s.clock.elapsedTime * 0.5) * 0.06, 0.55, dt);
    }
  });
  return (
    <group position={[-0.2, 0, 0]}>
      {/* before: 3 nodes × 4 A100 */}
      <Appear show={!after}>
        <Node cards={4} hot y={1.3} />
        <Node cards={4} hot y={0} />
        <Node cards={4} hot y={-1.3} />
        <Label font="mono" size={0.3} color="#c2410c" position={[0, -2.35, 1]}>
          12× A100 · 93.6 kWh/day
        </Label>
      </Appear>
      {/* after: 1 node × 2 H100 NVL */}
      <Appear show={after} delay={0.15}>
        <group scale={1.3}>
          <Node cards={2} hot={false} y={0} />
        </group>
        <Label font="mono" size={0.3} color={C.greenInk} position={[0, -1.25, 1]}>
          2× H100 NVL · 13.65 kWh/day
        </Label>
      </Appear>
      {/* CO2 */}
      <group ref={cloud} position={[2.3, 3.1, -0.5]}>
        <CloudShape />
        <Label size={0.62} color="#ffffff" position={[0, -0.05, 1.3]}>
          CO2
        </Label>
      </group>
      <Label show={after} size={1.35} color={C.greenInk} position={[5.9, 0.7, 0.5]}>
        −85.4%
      </Label>
      <Label show={after} font="body" size={0.32} color={C.muted} position={[5.9, -0.3, 0.5]}>
        energy & CO2
      </Label>
      <Ground near={near} active={active} y={-2.85} scale={22} opacity={0.32} far={9} />
    </group>
  );
}
