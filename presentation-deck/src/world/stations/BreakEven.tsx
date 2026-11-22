import { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { easing } from "maath";
import { Appear, C, Ground, Label, SATIN, type StationProps } from "../common";
import { ALPHA, BREAKEVEN_MAX, N, costsAt } from "../../content";

const L = 11.5; // x length for 0..250M tokens/day
const H = 6; // y height for $0..$200/day
const sx = (v: number) => (v / BREAKEVEN_MAX) * L;
const sy = (d: number) => (d / 200) * H;
const NODE_SPAN = N.nodeCapacityEq / ALPHA; // tokens/day one node can serve
const ZF = 0.85; // z of the API line and markers (in front of the blocks)

export function BreakEvenStation({ near, active, step, volume = 25e6 }: StationProps) {
  const scanner = useRef<THREE.Group>(null);
  const apiDot = useRef<THREE.Mesh>(null);
  const selfDot = useRef<THREE.Mesh>(null);

  const steps = useMemo(() => {
    const out: { x0: number; x1: number; h: number }[] = [];
    for (let k = 1; (k - 1) * NODE_SPAN < BREAKEVEN_MAX; k++) {
      out.push({ x0: sx((k - 1) * NODE_SPAN), x1: sx(Math.min(k * NODE_SPAN, BREAKEVEN_MAX)), h: sy(k * N.nodeDaily) });
    }
    return out;
  }, []);

  const greenZones = useMemo(() => {
    const zones: [number, number][] = [];
    let start: number | null = null;
    for (let v = 0.5e6; v <= BREAKEVEN_MAX; v += 0.25e6) {
      const c = costsAt(v);
      if (c.diff > 0 && start === null) start = v;
      if (c.diff <= 0 && start !== null) {
        zones.push([start, v]);
        start = null;
      }
    }
    if (start !== null) zones.push([start, BREAKEVEN_MAX]);
    return zones;
  }, []);

  const apiTop = sy((BREAKEVEN_MAX * N.apiPricePerM) / 1e6);
  const apiTube = useMemo(
    () => new THREE.TubeGeometry(new THREE.LineCurve3(new THREE.Vector3(0, 0, ZF), new THREE.Vector3(L, apiTop, ZF)), 8, 0.06, 20, false),
    [apiTop],
  );

  useFrame((_, dt) => {
    if (!near) return;
    const c = costsAt(volume);
    if (scanner.current) easing.damp(scanner.current.position, "x", sx(volume), 0.25, dt);
    if (apiDot.current) easing.damp(apiDot.current.position, "y", sy(c.api), 0.25, dt);
    if (selfDot.current) easing.damp(selfDot.current.position, "y", sy(c.self), 0.25, dt);
  });

  return (
    <group position={[-3.0, -3.0, 0]}>
      {/* base plate and back panel */}
      <RoundedBox args={[L + 1.4, 0.18, 2.6]} radius={0.08} smoothness={4} position={[L / 2, -0.09, 0]}>
        <meshPhysicalMaterial color={C.porcelain} {...SATIN} />
      </RoundedBox>
      <RoundedBox args={[L + 1.4, H + 0.5, 0.08]} radius={0.04} smoothness={4} position={[L / 2, (H + 0.5) / 2 - 0.05, -1.3]}>
        <meshPhysicalMaterial color={C.white} {...SATIN} roughness={0.6} />
      </RoundedBox>
      {[50, 100, 150, 200].map((d) => (
        <group key={d}>
          <mesh position={[L / 2, sy(d), -1.25]}>
            <boxGeometry args={[L + 0.6, 0.014, 0.01]} />
            <meshBasicMaterial color="#dbe2ec" />
          </mesh>
          <Label font="mono" size={0.25} color={C.muted} anchorX="right" position={[-0.35, sy(d), -1.2]}>
            {`$${d}`}
          </Label>
        </group>
      ))}
      {[0, 50, 100, 150, 200, 250].map((m) => (
        <Label key={m} font="mono" size={0.25} color={C.muted} position={[sx(m * 1e6), -0.42, 1.35]}>
          {m === 0 ? "0" : `${m}M`}
        </Label>
      ))}
      <Label font="body" size={0.28} color={C.muted} position={[L / 2, -0.95, 1.35]}>
        tokens per day
      </Label>

      {/* self-hosting: one more node each time capacity runs out */}
      {steps.map((st, i) => (
        <group key={i}>
          <RoundedBox args={[st.x1 - st.x0 - 0.06, st.h, 1.2]} radius={0.05} smoothness={3} position={[(st.x0 + st.x1) / 2, st.h / 2, 0]}>
            <meshPhysicalMaterial color="#b9d1fb" {...SATIN} />
          </RoundedBox>
          <mesh position={[(st.x0 + st.x1) / 2, st.h + 0.005, 0]}>
            <boxGeometry args={[st.x1 - st.x0 - 0.12, 0.03, 1.1]} />
            <meshPhysicalMaterial color={C.blue} {...SATIN} />
          </mesh>
          <Label font="mono" size={0.22} color={C.blueInk} anchorX="right" position={[st.x1 - 0.25, st.h - 0.32, 0.62]}>
            {`${i + 1} node${i ? "s" : ""}`}
          </Label>
        </group>
      ))}
      <Label size={0.38} color={C.blueInk} anchorX="left" position={[L + 0.2, steps[steps.length - 1].h, 0]}>
        Rent
      </Label>

      {/* API: linear */}
      <mesh geometry={apiTube}>
        <meshPhysicalMaterial color={C.amber} {...SATIN} />
      </mesh>
      <Label size={0.38} color={C.amberInk} anchorX="right" position={[L - 0.1, apiTop + 0.45, ZF]}>
        API
      </Label>

      {/* where renting is cheaper */}
      {greenZones.map(([a, b]) => (
        <Appear key={a} show={step >= 3} rise={0} position={[(sx(a) + sx(b)) / 2, 0.02, 1.08]}>
          <RoundedBox args={[sx(b) - sx(a), 0.05, 0.34]} radius={0.02}>
            <meshPhysicalMaterial color={C.green} {...SATIN} />
          </RoundedBox>
        </Appear>
      ))}

      {/* break-even pin */}
      <Appear show={step >= 1} position={[sx(N.breakEven), 0, ZF]}>
        <mesh position={[0, sy(N.nodeDaily) / 2, 0]}>
          <cylinderGeometry args={[0.018, 0.018, sy(N.nodeDaily), 12]} />
          <meshStandardMaterial color={C.greenInk} />
        </mesh>
        <mesh position={[0, sy(N.nodeDaily), 0]}>
          <sphereGeometry args={[0.17, 32, 32]} />
          <meshPhysicalMaterial color={C.green} {...SATIN} />
        </mesh>
        <Label size={0.34} color={C.greenInk} position={[-0.15, sy(N.nodeDaily) + 0.55, 0]}>
          53.4M
        </Label>
      </Appear>

      {/* the volume scanner */}
      <group ref={scanner} position={[sx(volume), 0, 0]}>
        <mesh position={[0, H / 2, -0.05]}>
          <boxGeometry args={[0.02, H, 2.4]} />
          <meshPhysicalMaterial color={C.white} transparent opacity={0.45} roughness={0.2} depthWrite={false} />
        </mesh>
        <mesh position={[0, H / 2, 1.16]}>
          <boxGeometry args={[0.022, H, 0.022]} />
          <meshBasicMaterial color={C.ink2} transparent opacity={0.55} />
        </mesh>
        <mesh ref={apiDot} position={[0, 0, ZF]}>
          <sphereGeometry args={[0.16, 32, 32]} />
          <meshPhysicalMaterial color={C.amber} {...SATIN} />
        </mesh>
        <mesh ref={selfDot} position={[0, 0, 0.62]}>
          <sphereGeometry args={[0.16, 32, 32]} />
          <meshPhysicalMaterial color={C.blue} {...SATIN} />
        </mesh>
      </group>

      <Ground near={near} active={active} y={-0.2} x={L / 2} scale={20} opacity={0.3} far={7} />
    </group>
  );
}
