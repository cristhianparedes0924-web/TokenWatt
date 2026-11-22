import { useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { easing } from "maath";
import { Appear, C, Ground, Label, SATIN, type StationProps } from "../common";

const MEDALS = [
  { x: -5.2, color: "#e9a92f", metal: 0.35, rough: 0.3 },
  { x: 0, color: C.green, metal: 0.2, rough: 0.32 },
  { x: 5.2, color: C.violet, metal: 0.2, rough: 0.32 },
];

/** A standing medallion that turns gently to catch the light. */
function Medal({ i }: { i: number }) {
  const g = useRef<THREE.Group>(null);
  const d = MEDALS[i];
  useFrame((s) => {
    if (g.current) g.current.rotation.y = Math.sin(s.clock.elapsedTime * 0.6 + i * 1.3) * 0.38;
  });
  return (
    <group ref={g}>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.95, 0.95, 0.18, 96]} />
        <meshPhysicalMaterial color={d.color} metalness={d.metal} roughness={d.rough} clearcoat={0.8} clearcoatRoughness={0.2} />
      </mesh>
      <mesh>
        <torusGeometry args={[0.95, 0.05, 20, 96]} />
        <meshPhysicalMaterial color={d.color} metalness={d.metal} roughness={0.2} clearcoat={1} />
      </mesh>
      <mesh position={[0, 0, 0.092]}>
        <circleGeometry args={[0.72, 64]} />
        <meshPhysicalMaterial color={C.white} {...SATIN} />
      </mesh>
      <Label size={0.78} color={C.ink} position={[0, 0.02, 0.1]}>
        {String(i + 1)}
      </Label>
    </group>
  );
}

export function TakeawaysStation({ near, active, step }: StationProps) {
  const lift = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    if (lift.current) easing.damp(lift.current.position, "y", 0, 0.6, dt);
  });
  return (
    <group>
      <group ref={lift}>
        {MEDALS.map((m, i) => (
          <Appear key={i} show={step >= i} position={[m.x, 1.75, 0]} rise={1.2}>
            <Medal i={i} />
          </Appear>
        ))}
      </group>
      <Ground near={near} active={active} y={0.2} scale={20} opacity={0.22} blur={3.5} far={4} />
    </group>
  );
}
