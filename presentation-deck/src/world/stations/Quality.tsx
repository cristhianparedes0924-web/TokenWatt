import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBoxGeometry } from "three-stdlib";
import { C, Ground, SATIN, type StationProps } from "../common";
import { N } from "../../content";

const COLS = 19;

/** One rounded tile per test, flipping from grey to green in a diagonal wave. */
export function QualityStation({ active, near }: StationProps) {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const since = useRef<number | null>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);
  const col = useMemo(() => new THREE.Color(), []);
  const grey = useMemo(() => new THREE.Color("#dfe5ee"), []);
  const green = useMemo(() => new THREE.Color(C.green), []);
  const rows = Math.ceil(N.tests / COLS);
  const geo = useMemo(() => new RoundedBoxGeometry(1, 1, 0.32, 3, 0.14), []);
  const colors = useMemo(() => {
    const a = new Float32Array(N.tests * 3);
    for (let i = 0; i < N.tests; i++) a.set([grey.r, grey.g, grey.b], i * 3);
    return a;
  }, [grey]);

  useLayoutEffect(() => {
    since.current = null;
  }, [active]);

  useFrame((s) => {
    const m = mesh.current;
    if (!near || !m) return;
    const t = s.clock.elapsedTime;
    if (active && since.current === null) since.current = t + 0.5;
    const el = active && since.current !== null ? t - since.current : -1;
    for (let i = 0; i < N.tests; i++) {
      const c = i % COLS;
      const r = Math.floor(i / COLS);
      const delay = (c + (rows - r)) * 0.04;
      const p = THREE.MathUtils.clamp((el - delay) / 0.5, 0, 1);
      const e = p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; // ease in-out
      tmp.position.set((c - (COLS - 1) / 2) * 0.44, (r - (rows - 1) / 2) * 0.44, Math.sin(e * Math.PI) * 0.25);
      tmp.rotation.set(Math.PI * (1 - e), 0, 0);
      tmp.scale.setScalar(0.38);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
      col.copy(grey).lerp(green, e);
      m.setColorAt(i, col);
    }
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });

  return (
    <group position={[4.6, 0.7, -1]} rotation={[0, -0.3, 0]}>
      <instancedMesh ref={mesh} args={[geo, undefined, N.tests]}>
        <meshPhysicalMaterial {...SATIN} />
        <instancedBufferAttribute attach="instanceColor" args={[colors, 3]} />
      </instancedMesh>
      <Ground near={near} active={active} y={-3.2} scale={14} opacity={0.25} far={6} />
    </group>
  );
}
