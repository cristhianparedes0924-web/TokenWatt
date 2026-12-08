import { useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { Appear, C, Drift, Ground, Label, SATIN, type StationProps } from "../common";

const BASE = -1.6;

/** Stack of coins/discs representing recurring API vs. GPU rental spend. */
function SpendIcon() {
  const g = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (g.current) g.current.rotation.y = Math.sin(s.clock.elapsedTime * 0.55) * 0.3;
  });
  return (
    <group ref={g}>
      {[0, 0.32, 0.64].map((y, i) => (
        <mesh key={i} position={[0, y - 0.3, 0]}>
          <cylinderGeometry args={[0.72, 0.72, 0.2, 48]} />
          <meshPhysicalMaterial color={i === 2 ? C.amber : "#fbbf24"} {...SATIN} metalness={0.22} />
        </mesh>
      ))}
    </group>
  );
}

/** Precision GPU module representing hardware sizing & VRAM limits. */
function SizingIcon() {
  const g = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (g.current) g.current.rotation.y = Math.sin(s.clock.elapsedTime * 0.55 + 1.2) * 0.3;
  });
  return (
    <group ref={g}>
      <RoundedBox args={[1.55, 1.05, 0.34]} radius={0.1} smoothness={4}>
        <meshPhysicalMaterial color={C.graphite} {...SATIN} />
      </RoundedBox>
      <RoundedBox args={[0.68, 0.68, 0.38]} radius={0.07} smoothness={3} position={[-0.28, 0, 0.02]}>
        <meshPhysicalMaterial color={C.blue} {...SATIN} />
      </RoundedBox>
      <mesh position={[0.42, 0.2, 0.18]}>
        <boxGeometry args={[0.38, 0.12, 0.03]} />
        <meshStandardMaterial color={C.silver} roughness={0.35} />
      </mesh>
      <mesh position={[0.42, -0.05, 0.18]}>
        <boxGeometry args={[0.38, 0.12, 0.03]} />
        <meshStandardMaterial color={C.silver} roughness={0.35} />
      </mesh>
    </group>
  );
}

/** Clean energy ring representing Scope 2 electricity & carbon reporting. */
function EnergyIcon() {
  const ring = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    if (ring.current) ring.current.rotation.z -= dt * 0.45;
  });
  return (
    <group>
      <group ref={ring}>
        <mesh>
          <torusGeometry args={[0.68, 0.12, 24, 64]} />
          <meshPhysicalMaterial color={C.green} {...SATIN} />
        </mesh>
      </group>
      <mesh>
        <sphereGeometry args={[0.34, 40, 40]} />
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </mesh>
    </group>
  );
}

const PILLARS = [
  { x: -4.8, title: "CTO & FinOps", sub: "API vs. hourly rental", color: C.amberInk, accent: C.amber },
  { x: 0, title: "Engineering Leads", sub: "VRAM & load sizing", color: C.blueInk, accent: C.blue },
  { x: 4.8, title: "ESG & Sustainability", sub: "kWh & Scope 2 CO2e", color: C.greenInk, accent: C.green },
];

/** Three stakeholder pillars showing who faces the LLM infrastructure decision (3 objects total). */
export function ProblemStation({ near, active, step }: StationProps) {
  return (
    <group position={[0, 0.45, 0]}>
      {PILLARS.map((p, i) => (
        <Appear key={p.title} show={step >= 0} delay={i * 0.12} position={[p.x, 0, 0]} rise={0.7}>
          <Drift amp={0.06} speed={0.55} phase={i * 1.1}>
            {/* pedestal */}
            <RoundedBox args={[3.4, 0.32, 2.0]} radius={0.09} smoothness={4} position={[0, BASE, 0]}>
              <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
            </RoundedBox>
            <RoundedBox args={[3.44, 0.06, 2.04]} radius={0.03} position={[0, BASE + 0.16, 0]}>
              <meshPhysicalMaterial color={p.accent} {...SATIN} />
            </RoundedBox>
            {/* emblem */}
            <group position={[0, BASE + 1.25, 0]}>
              {i === 0 && <SpendIcon />}
              {i === 1 && <SizingIcon />}
              {i === 2 && <EnergyIcon />}
            </group>
            {/* labels */}
            <Label size={0.4} color={p.color} position={[0, BASE - 0.55, 0.2]}>
              {p.title}
            </Label>
            <Label font="body" size={0.25} color={C.muted} position={[0, BASE - 0.98, 0.2]}>
              {p.sub}
            </Label>
          </Drift>
        </Appear>
      ))}
      <Ground near={near} active={active} y={BASE - 1.35} scale={22} opacity={0.28} far={7} />
    </group>
  );
}
