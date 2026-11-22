import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox, useTexture } from "@react-three/drei";
import { Appear, C, Flow, Ground, Label, SATIN, type StationProps, type V3 } from "../common";
import { N } from "../../content";
import dashUrl from "../../assets/dashboard-1440.png";

const SOURCES = [
  { label: `OpenRouter · ${N.models} models`, color: C.amber },
  { label: `Vast.ai · ${N.offers} GPU offers`, color: C.blue },
  { label: `${N.gpuSpecs} GPU specs`, color: C.violet },
  { label: `${N.benchmarks} benchmarks`, color: "#38bdf8" },
  { label: `${N.grids} power grids (EPA)`, color: C.green },
];
const SY = [2.4, 1.1, -0.2, -1.5, -2.8];

export function terminalTexture(lines: { t: string; c: string }[], w = 1024, h = 470) {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  const g = cv.getContext("2d")!;
  g.fillStyle = "#0f172a";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#1e293b";
  g.fillRect(0, 0, w, 40);
  ["#f87171", "#fbbf24", "#34d399"].forEach((c, i) => {
    g.fillStyle = c;
    g.beginPath();
    g.arc(26 + i * 26, 20, 8, 0, Math.PI * 2);
    g.fill();
  });
  g.font = "600 25px 'JetBrains Mono', ui-monospace, monospace";
  lines.forEach((l, i) => {
    g.fillStyle = l.c;
    g.fillText(l.t, 24, 82 + i * 46);
  });
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export const CLI_LINES = [
  { t: "$ tokenwatt compare --model llama-3.1-70b \\", c: "#93c5fd" },
  { t: "    --tokens-in 20M --tokens-out 5M --gpu 'A100 SXM4'", c: "#93c5fd" },
  { t: "Required VRAM     84.00 GB   (node: 160 GB)", c: "#e2e8f0" },
  { t: "API cost          $18.00 / day", c: "#fcd34d" },
  { t: "Self-hosted       $38.47 / day   (4x A100)", c: "#e2e8f0" },
  { t: "-> API IS CHEAPER", c: "#fbbf24" },
  { t: "Electricity       31.20 kWh/day · 10.86 kg CO2e", c: "#86efac" },
  { t: "$ _", c: "#93c5fd" },
];

function Screens({ show }: { show: boolean }) {
  const dash = useTexture(dashUrl);
  useLayoutEffect(() => {
    dash.colorSpace = THREE.SRGBColorSpace;
    dash.anisotropy = 8;
    dash.needsUpdate = true;
  }, [dash]);
  const cli = useMemo(() => terminalTexture(CLI_LINES), []);
  return (
    <Appear show={show} position={[6.2, 0, 0]} rotation={[0, -0.3, 0]}>
      <group position={[0, 1.35, 0]}>
        <RoundedBox args={[3.55, 2.8, 0.14]} radius={0.08} smoothness={4}>
          <meshPhysicalMaterial color={C.white} {...SATIN} />
        </RoundedBox>
        <mesh position={[0, 0, 0.075]}>
          <planeGeometry args={[3.35, 2.56]} />
          <meshBasicMaterial map={dash} toneMapped={false} />
        </mesh>
        <Label font="mono" size={0.2} color={C.muted} position={[0, 1.66, 0]} letterSpacing={0.08}>
          STREAMLIT DASHBOARD
        </Label>
      </group>
      <group position={[0, -1.45, 0]}>
        <RoundedBox args={[3.55, 1.8, 0.14]} radius={0.08} smoothness={4}>
          <meshPhysicalMaterial color={C.graphite} {...SATIN} />
        </RoundedBox>
        <mesh position={[0, 0, 0.075]}>
          <planeGeometry args={[3.35, 1.58]} />
          <meshBasicMaterial map={cli} toneMapped={false} />
        </mesh>
        <Label font="mono" size={0.2} color={C.muted} position={[0, -1.15, 0]} letterSpacing={0.08}>
          COMMAND LINE
        </Label>
      </group>
    </Appear>
  );
}

function Engine() {
  const cube = useRef<THREE.Group>(null);
  const ring = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    if (cube.current) cube.current.rotation.y += dt * 0.35;
    if (ring.current) ring.current.rotation.z -= dt * 0.5;
  });
  return (
    <group>
      <group ref={cube} rotation={[0.35, 0.5, 0]}>
        <RoundedBox args={[1.35, 1.35, 1.35]} radius={0.22} smoothness={5}>
          <meshPhysicalMaterial color={C.indigo} {...SATIN} />
        </RoundedBox>
      </group>
      <group rotation={[1.1, 0.3, 0]}>
        <group ref={ring}>
          <mesh>
            <torusGeometry args={[1.18, 0.035, 16, 96]} />
            <meshPhysicalMaterial color={C.white} {...SATIN} />
          </mesh>
          <mesh position={[1.18, 0, 0]}>
            <sphereGeometry args={[0.09, 20, 20]} />
            <meshPhysicalMaterial color={C.indigo} {...SATIN} />
          </mesh>
        </group>
      </group>
    </group>
  );
}

export function DataStation({ near, active, step }: StationProps) {
  const dbIn: V3 = [-2.6, 0, 0];
  return (
    <group position={[0, 0.2, 0]}>
      {/* sources */}
      {SOURCES.map((s, i) => (
        <group key={s.label}>
          <mesh position={[-5.6, SY[i], 0]}>
            <sphereGeometry args={[0.3, 48, 48]} />
            <meshPhysicalMaterial color={s.color} {...SATIN} />
          </mesh>
          <Label font="body" size={0.3} anchorX="right" position={[-6.1, SY[i], 0]} color={C.ink2}>
            {s.label}
          </Label>
          <Flow points={[[-5.3, SY[i], 0], [-3.9, SY[i] * 0.55, 0.3], dbIn]} color={s.color} count={4} speed={0.14} />
        </group>
      ))}

      {/* SQLite */}
      <group position={[-1.6, 0, 0]}>
        {[0.62, 0, -0.62].map((y) => (
          <group key={y} position={[0, y, 0]}>
            <mesh>
              <cylinderGeometry args={[1, 1, 0.5, 64]} />
              <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
            </mesh>
            <mesh position={[0, 0.27, 0]}>
              <cylinderGeometry args={[1.004, 1.004, 0.04, 64]} />
              <meshPhysicalMaterial color={C.blue} {...SATIN} />
            </mesh>
          </group>
        ))}
        <Label size={0.4} position={[0, -1.45, 0]}>
          SQLite
        </Label>
      </group>

      {/* engine */}
      <Flow points={[[-0.6, 0, 0], [0.4, 0.1, 0.3], [1.2, 0, 0]]} color={C.indigo} count={4} show={step >= 1} />
      <Appear show={step >= 1} position={[2.2, 0, 0]}>
        <Engine />
        <Label size={0.4} position={[0, -1.65, 0]}>
          Python engine
        </Label>
        <Label font="mono" size={0.22} color={C.muted} position={[0, -2.12, 0]}>
          sizing · cost · carbon
        </Label>
      </Appear>

      {/* views */}
      <Flow points={[[3.2, 0.15, 0], [4.0, 0.9, 0.2], [4.65, 1.35, 0.4]]} color={C.blue} count={3} show={step >= 2} />
      <Flow points={[[3.2, -0.15, 0], [4.0, -0.9, 0.2], [4.65, -1.45, 0.4]]} color={C.blue} count={3} show={step >= 2} />
      <Screens show={step >= 2} />

      <Ground near={near} active={active} y={-3.7} scale={26} opacity={0.28} far={8} />
    </group>
  );
}
