import { useMemo, useRef } from "react";
import type { ReactNode } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { ContactShadows, Text } from "@react-three/drei";
import { easing } from "maath";
import fontDisplay from "@fontsource/inter/files/inter-latin-700-normal.woff?url";
import fontBody from "@fontsource/inter/files/inter-latin-600-normal.woff?url";
import fontMono from "@fontsource/jetbrains-mono/files/jetbrains-mono-latin-600-normal.woff?url";

export const FONTS = { display: fontDisplay, mono: fontMono, body: fontBody };

/** Light "studio" palette. *Ink variants are for text on the light background. */
export const C = {
  bg: "#eef2f7",
  ink: "#0f172a",
  ink2: "#334155",
  muted: "#64748b",
  line: "#cbd5e1",
  white: "#ffffff",
  porcelain: "#f8fafc",
  silver: "#d6dbe3",
  graphite: "#2a3342",
  amber: "#f5a524",
  amberInk: "#b45309",
  blue: "#4f8df7",
  blueInk: "#1d4ed8",
  violet: "#8b6cf6",
  violetInk: "#6d28d9",
  green: "#16b981",
  greenInk: "#047857",
  red: "#f0506e",
  redInk: "#be123c",
  indigo: "#6366f1",
  indigoInk: "#4338ca",
  gold: "#d8a93b",
};

export type V3 = [number, number, number];

/** Props every station receives. */
export type StationProps = { active: boolean; near: boolean; step: number; volume?: number };

/* ---------- materials (spread into meshPhysicalMaterial) ---------- */
export const SATIN = { roughness: 0.38, metalness: 0, clearcoat: 0.6, clearcoatRoughness: 0.35 } as const;
export const MATTE = { roughness: 0.7, metalness: 0 } as const;
export const METAL = { roughness: 0.28, metalness: 1 } as const;

/** 3D text that fades in/out with `show`. */
export function Label({
  children,
  show = true,
  size = 0.4,
  color = C.ink,
  font = "display",
  position,
  rotation,
  anchorX = "center",
  anchorY = "middle",
  maxWidth,
  lineHeight,
  textAlign,
  letterSpacing,
}: {
  children: ReactNode;
  show?: boolean;
  size?: number;
  color?: string;
  font?: keyof typeof FONTS;
  position?: V3;
  rotation?: V3;
  anchorX?: "left" | "center" | "right";
  anchorY?: "top" | "middle" | "bottom";
  maxWidth?: number;
  lineHeight?: number;
  textAlign?: "left" | "center" | "right";
  letterSpacing?: number;
}) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const ref = useRef<any>(null);
  const o = useRef({ v: show ? 1 : 0 });
  useFrame((_, dt) => {
    easing.damp(o.current, "v", show ? 1 : 0, 0.22, dt);
    if (ref.current) {
      ref.current.fillOpacity = o.current.v;
      ref.current.visible = o.current.v > 0.01;
    }
  });
  return (
    <Text
      ref={ref}
      font={FONTS[font]}
      fontSize={size}
      color={color}
      position={position}
      rotation={rotation}
      anchorX={anchorX}
      anchorY={anchorY}
      maxWidth={maxWidth}
      lineHeight={lineHeight}
      textAlign={textAlign}
      letterSpacing={letterSpacing ?? (font === "display" ? -0.02 : 0)}
      material-toneMapped={false}
      material-transparent
    >
      {children}
    </Text>
  );
}

/**
 * Spring-driven entrance: scales up from 0 and rises into place with a slight settle.
 * Leaves quickly when `show` turns false.
 */
export function Appear({
  show,
  delay = 0,
  children,
  position,
  rotation,
  rise = 0.5,
  stiffness = 110,
  damping = 0.72,
}: {
  show: boolean;
  delay?: number;
  children: ReactNode;
  position?: V3;
  rotation?: V3;
  rise?: number;
  stiffness?: number;
  damping?: number;
}) {
  const outer = useRef<THREE.Group>(null);
  const inner = useRef<THREE.Group>(null);
  const s = useRef({ p: show ? 1 : 0, v: 0, armAt: 0, last: show });
  useFrame((state, dt) => {
    const st = s.current;
    const t = state.clock.elapsedTime;
    if (show !== st.last) {
      st.last = show;
      st.armAt = t + (show ? delay : 0);
    }
    const target = show && t >= st.armAt ? 1 : 0;
    const n = Math.min(24, Math.max(1, Math.ceil(dt / (1 / 120))));
    const h = Math.min(dt, 0.2) / n;
    for (let i = 0; i < n; i++) {
      if (target === 1) {
        const c = 2 * damping * Math.sqrt(stiffness);
        st.v += (-stiffness * (st.p - 1) - c * st.v) * h;
        st.p += st.v * h;
      } else {
        st.v = 0;
        st.p += (0 - st.p) * (1 - Math.exp(-h * 14));
      }
    }
    if (inner.current) {
      inner.current.scale.setScalar(Math.max(st.p, 1e-4));
      inner.current.position.y = (1 - Math.min(st.p, 1)) * -rise;
    }
    if (outer.current) outer.current.visible = st.p > 0.003;
  });
  return (
    <group ref={outer} position={position} rotation={rotation}>
      <group ref={inner}>{children}</group>
    </group>
  );
}

/** Soft contact shadow on an invisible floor. Only rendered near the active slide. */
export function Ground({
  near,
  active,
  y,
  x = 0,
  z = 0,
  scale = 24,
  opacity = 0.42,
  blur = 2.8,
  far = 10,
}: {
  near: boolean;
  active: boolean;
  y: number;
  x?: number;
  z?: number;
  scale?: number;
  opacity?: number;
  blur?: number;
  far?: number;
}) {
  if (!near) return null;
  return (
    <ContactShadows
      position={[x, y, z]}
      scale={scale}
      resolution={512}
      blur={blur}
      opacity={opacity}
      far={far}
      color="#1e293b"
      frames={active ? Infinity : 2}
    />
  );
}

/** A thin, quiet connector with small beads travelling along it (a data-flow diagram, not particles). */
export function Flow({
  points,
  color = C.blue,
  count = 5,
  speed = 0.16,
  show = true,
  size = 0.075,
}: {
  points: V3[];
  color?: string;
  count?: number;
  speed?: number;
  show?: boolean;
  size?: number;
}) {
  const curve = useMemo(
    () => new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(points)],
  );
  const tube = useMemo(() => new THREE.TubeGeometry(curve, 64, 0.016, 8, false), [curve]);
  const mesh = useRef<THREE.InstancedMesh>(null);
  const tubeMat = useRef<THREE.MeshStandardMaterial>(null);
  const k = useRef({ v: show ? 1 : 0 });
  const tmp = useMemo(() => new THREE.Object3D(), []);
  useFrame((state, dt) => {
    easing.damp(k.current, "v", show ? 1 : 0, 0.3, dt);
    if (tubeMat.current) tubeMat.current.opacity = 0.9 * k.current.v;
    const m = mesh.current;
    if (!m) return;
    const t = state.clock.elapsedTime * speed;
    for (let i = 0; i < count; i++) {
      const u = (t + i / count) % 1;
      curve.getPointAt(u, tmp.position);
      const edge = Math.min(1, u / 0.08, (1 - u) / 0.08); // shrink at both ends
      tmp.scale.setScalar(Math.max(size * k.current.v * edge, 1e-4));
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
    m.visible = k.current.v > 0.01;
  });
  return (
    <group>
      <mesh geometry={tube}>
        <meshStandardMaterial ref={tubeMat} color="#c3ccd9" roughness={0.6} transparent opacity={0.9} />
      </mesh>
      <instancedMesh ref={mesh} args={[undefined, undefined, count]}>
        <sphereGeometry args={[1, 20, 20]} />
        <meshPhysicalMaterial color={color} {...SATIN} />
      </instancedMesh>
    </group>
  );
}

/** Slow, small float for hero objects (no wobble). */
export function Drift({ children, amp = 0.08, speed = 0.6, phase = 0 }: { children: ReactNode; amp?: number; speed?: number; phase?: number }) {
  const g = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (g.current) g.current.position.y = Math.sin(s.clock.elapsedTime * speed + phase) * amp;
  });
  return <group ref={g}>{children}</group>;
}

export function mulberry(seed: number) {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
