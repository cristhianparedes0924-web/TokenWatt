import { useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { Appear, C, Flow, Ground, Label, SATIN, type StationProps } from "../common";

const NODES = [
  { x: -5.4, num: "01", tag: "VRAM", color: C.red },
  { x: -1.8, num: "02", tag: "LOAD", color: C.amber },
  { x: 1.8, num: "03", tag: "JSON", color: C.violet },
  { x: 5.4, num: "04", tag: "SYNC", color: C.indigo },
];

function MilestoneBlock({ color, num, tag, idx }: { color: string; num: string; tag: string; idx: number }) {
  const g = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (g.current) g.current.rotation.y = Math.sin(s.clock.elapsedTime * 0.5 + idx * 1.1) * 0.25;
  });
  return (
    <group ref={g}>
      <RoundedBox args={[1.65, 1.25, 0.42]} radius={0.14} smoothness={4}>
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </RoundedBox>
      <RoundedBox args={[1.69, 0.16, 0.46]} radius={0.05} position={[0, 0.58, 0]}>
        <meshPhysicalMaterial color={color} {...SATIN} />
      </RoundedBox>
      <Label size={0.5} color={C.ink} position={[0, 0.04, 0.23]}>
        {num}
      </Label>
      <Label font="mono" size={0.21} color={C.muted} position={[0, -0.38, 0.23]} letterSpacing={0.1}>
        {tag}
      </Label>
    </group>
  );
}

/** Four lesson milestones connected left-to-right (4 objects total). */
export function ChallengesStation({ near, active, step }: StationProps) {
  const y = 1.05;
  return (
    <group>
      {NODES.map((n, i) => (
        <group key={n.num}>
          {i > 0 && (
            <Flow
              points={[
                [NODES[i - 1].x + 0.9, y, 0],
                [(NODES[i - 1].x + n.x) / 2, y + 0.18, 0.2],
                [n.x - 0.9, y, 0],
              ]}
              color={n.color}
              count={3}
              speed={0.2}
              show={step >= i}
            />
          )}
          <Appear show={step >= i} position={[n.x, y, 0]} rise={0.75}>
            <MilestoneBlock color={n.color} num={n.num} tag={n.tag} idx={i} />
          </Appear>
        </group>
      ))}
      <Ground near={near} active={active} y={-0.35} scale={22} opacity={0.22} blur={3.2} far={5} />
    </group>
  );
}
