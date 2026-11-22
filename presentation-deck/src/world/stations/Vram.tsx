import { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { easing } from "maath";
import { Appear, C, Ground, Label, SATIN, type StationProps, type V3 } from "../common";
import { N } from "../../content";

const U = 0.05; // world units per GB
const BASE = -3.2;

type Box = { name: string; gb: number; x: number; w: number };
const BOXES: Box[] = [
  { name: "RTX 4090", gb: N.rtx4090GB, x: -4.6, w: 2.0 },
  { name: "H100 NVL", gb: N.h100nvlGB, x: 0, w: 2.2 },
  { name: "4× A100", gb: N.a100NodeGB, x: 4.6, w: 2.8 },
];

const TINT = { idle: "#dbe4f1", bad: "#fecdd3", good: "#bbf7d0" };
const CAP = { idle: "#aab4c3", bad: C.red, good: C.green };

/** A frosted-glass memory container with a coloured rim that reacts to the fit. */
function Container({ box, state }: { box: Box; state: "idle" | "bad" | "good" }) {
  const h = box.gb * U;
  const glass = useRef<THREE.MeshPhysicalMaterial>(null);
  const caps = useRef<(THREE.MeshPhysicalMaterial | null)[]>([]);
  const tint = useMemo(() => new THREE.Color(), []);
  const cap = useMemo(() => new THREE.Color(), []);
  useFrame((_, dt) => {
    tint.set(TINT[state]);
    cap.set(CAP[state]);
    if (glass.current) easing.dampC(glass.current.color, tint, 0.25, dt);
    caps.current.forEach((m) => m && easing.dampC(m.color, cap, 0.25, dt));
  });
  return (
    <group position={[box.x, BASE, 0]}>
      <RoundedBox args={[box.w, h, 2]} radius={0.07} smoothness={4} position={[0, h / 2, 0]}>
        <meshPhysicalMaterial
          ref={glass}
          color={TINT.idle}
          transparent
          opacity={0.42}
          roughness={0.12}
          metalness={0}
          clearcoat={1}
          clearcoatRoughness={0.08}
          depthWrite={false}
        />
      </RoundedBox>
      {/* rims */}
      {[0.02, h - 0.02].map((y, i) => (
        <RoundedBox key={i} args={[box.w + 0.06, 0.06, 2.06]} radius={0.03} position={[0, y, 0]}>
          <meshPhysicalMaterial ref={(m) => void (caps.current[i] = m)} color={CAP.idle} {...SATIN} />
        </RoundedBox>
      ))}
      <Label size={0.42} position={[0, -0.6, 2.4]}>
        {`${box.gb} GB`}
      </Label>
      <Label font="mono" size={0.24} color={C.muted} position={[0, -1.08, 2.4]}>
        {box.name}
      </Label>
    </group>
  );
}

export function VramStation({ near, active, step }: StationProps) {
  const block = useRef<THREE.Group>(null);
  const blockH = N.needVramGB * U;
  const target: V3 = step === 0 ? [2.3, 1.9, 2.3] : step === 1 ? [-4.6, BASE + blockH / 2 + 0.06, 0] : [4.6, BASE + blockH / 2 + 0.06, 0];
  useFrame((s, dt) => {
    if (!near || !block.current) return;
    easing.damp3(block.current.position, target, 0.5, dt);
    easing.damp(block.current.rotation, "y", step === 0 ? -0.35 + Math.sin(s.clock.elapsedTime * 0.5) * 0.08 : 0, 0.5, dt);
  });
  const blockTop = BASE + 0.06 + blockH;
  const top4090 = BASE + N.rtx4090GB * U;
  const topA100 = BASE + N.a100NodeGB * U;
  return (
    <group>
      <RoundedBox args={[15.4, 0.22, 4.2]} radius={0.1} smoothness={4} position={[0, BASE - 0.11, 0]}>
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </RoundedBox>
      {BOXES.map((b, i) => (
        <Container key={b.name} box={b} state={i === 0 && step === 1 ? "bad" : i === 2 && step >= 2 ? "good" : "idle"} />
      ))}

      {/* the model: a stacked memory block */}
      <group ref={block} position={[2.3, 1.9, 2.3]}>
        <RoundedBox args={[1.7, blockH, 1.7]} radius={0.1} smoothness={4}>
          <meshPhysicalMaterial color={C.violet} {...SATIN} />
        </RoundedBox>
        {Array.from({ length: 11 }, (_, i) => (
          <mesh key={i} position={[0, -blockH / 2 + 0.35 + i * ((blockH - 0.7) / 10), 0]}>
            <boxGeometry args={[1.715, 0.025, 1.715]} />
            <meshStandardMaterial color="#b8a6fb" roughness={0.4} />
          </mesh>
        ))}
        <Label size={0.52} color="#ffffff" position={[0, -0.45, 0.87]}>
          70B
        </Label>
        <Label font="mono" size={0.22} color="#ede9fe" position={[0, -1.0, 0.87]}>
          INT8
        </Label>
        <Label size={0.4} color={C.violetInk} position={[0, blockH / 2 + 0.42, 0]}>
          84 GB
        </Label>
      </group>

      {/* step 1: overflow */}
      <Appear show={step === 1} rise={0} position={[-4.6, (top4090 + blockTop) / 2, 0]}>
        <RoundedBox args={[1.86, blockTop - top4090, 1.86]} radius={0.05}>
          <meshPhysicalMaterial color={C.red} transparent opacity={0.4} roughness={0.3} depthWrite={false} />
        </RoundedBox>
        <Label size={0.56} color={C.redInk} anchorX="left" position={[1.25, 0.05, 0.4]}>
          −36 GB
        </Label>
      </Appear>

      {/* step 2: headroom */}
      <Appear show={step >= 2} rise={0} position={[4.6, (blockTop + topA100) / 2, 0]}>
        <RoundedBox args={[2.6, topA100 - blockTop - 0.1, 1.85]} radius={0.05}>
          <meshPhysicalMaterial color={C.green} transparent opacity={0.22} roughness={0.3} depthWrite={false} />
        </RoundedBox>
        <Label size={0.5} color={C.greenInk} position={[0, 0, 1.3]}>
          +76 GB
        </Label>
      </Appear>

      <Ground near={near} active={active} y={BASE - 0.23} scale={24} opacity={0.3} />
    </group>
  );
}
