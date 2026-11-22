import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { C, Drift, Ground, Label, METAL, SATIN, type StationProps } from "../common";

const PADS_PER_SIDE = 16;
const COINS = 22;

/** Hero shot: a chip package (substrate, gold pads, aluminium lid) with a slow ring of token coins. */
export function TitleStation({ near, active }: StationProps) {
  const chip = useRef<THREE.Group>(null);
  const ring = useRef<THREE.Group>(null);
  const pads = useRef<THREE.InstancedMesh>(null);
  const coins = useRef<THREE.InstancedMesh>(null);
  const tmp = useMemo(() => new THREE.Object3D(), []);

  useLayoutEffect(() => {
    const m = pads.current;
    if (m) {
      let i = 0;
      for (let side = 0; side < 4; side++)
        for (let k = 0; k < PADS_PER_SIDE; k++) {
          const u = -2.1 + (4.2 * k) / (PADS_PER_SIDE - 1);
          const e = 2.3;
          const [x, z] = side === 0 ? [u, e] : side === 1 ? [u, -e] : side === 2 ? [e, u] : [-e, u];
          tmp.position.set(x, 0.15, z);
          tmp.rotation.set(0, side >= 2 ? Math.PI / 2 : 0, 0);
          tmp.scale.set(1, 1, 1);
          tmp.updateMatrix();
          m.setMatrixAt(i++, tmp.matrix);
        }
      m.instanceMatrix.needsUpdate = true;
    }
    const c = coins.current;
    if (c) {
      for (let i = 0; i < COINS; i++) {
        const a = (i / COINS) * Math.PI * 2;
        tmp.position.set(Math.cos(a) * 3.85, 0, Math.sin(a) * 3.85);
        tmp.rotation.set(0, -a, 0);
        tmp.scale.set(1, 1, 1);
        tmp.updateMatrix();
        c.setMatrixAt(i, tmp.matrix);
      }
      c.instanceMatrix.needsUpdate = true;
    }
  }, [tmp]);

  const coinColors = useMemo(() => {
    const palette = [C.porcelain, C.indigo, C.silver, C.blue];
    const arr = new Float32Array(COINS * 3);
    for (let i = 0; i < COINS; i++) {
      const col = new THREE.Color(palette[i % palette.length]);
      arr.set([col.r, col.g, col.b], i * 3);
    }
    return arr;
  }, []);

  const caps = useMemo(() => {
    const out: { p: [number, number, number]; c: string }[] = [];
    for (let i = 0; i < 6; i++) {
      out.push({ p: [-1.5 + i * 0.6, 0.2, 1.95], c: i % 2 ? "#a08560" : "#9aa3af" });
      out.push({ p: [-1.5 + i * 0.6, 0.2, -1.95], c: i % 2 ? "#9aa3af" : "#a08560" });
    }
    return out;
  }, []);

  useFrame((s, dt) => {
    if (!near) return;
    const t = s.clock.elapsedTime;
    if (chip.current) chip.current.rotation.y = -0.55 + Math.sin(t * 0.25) * 0.12;
    if (ring.current) ring.current.rotation.y += dt * 0.12;
  });

  return (
    <group position={[4.7, 0.3, 0]} scale={0.86}>
      <Drift amp={0.1} speed={0.5}>
        <group ref={chip} rotation={[0.62, -0.55, 0.06]}>
          {/* substrate */}
          <RoundedBox args={[5.2, 0.28, 5.2]} radius={0.1} smoothness={4}>
            <meshPhysicalMaterial color="#1d2636" {...SATIN} roughness={0.5} />
          </RoundedBox>
          {/* gold pads */}
          <instancedMesh ref={pads} args={[undefined, undefined, PADS_PER_SIDE * 4]}>
            <boxGeometry args={[0.15, 0.03, 0.34]} />
            <meshStandardMaterial color={C.gold} {...METAL} />
          </instancedMesh>
          {/* small components */}
          {caps.map((c, i) => (
            <mesh key={i} position={c.p}>
              <boxGeometry args={[0.24, 0.12, 0.13]} />
              <meshStandardMaterial color={c.c} roughness={0.45} metalness={0.3} />
            </mesh>
          ))}
          {/* aluminium lid */}
          <RoundedBox args={[3.4, 0.24, 3.4]} radius={0.08} smoothness={4} position={[0, 0.26, 0]}>
            <meshStandardMaterial color="#cfd5dd" {...METAL} roughness={0.34} />
          </RoundedBox>
          <Label size={0.36} color="#6b7584" position={[0, 0.386, 0.05]} rotation={[-Math.PI / 2, 0, 0]} letterSpacing={0.06}>
            TOKENWATT
          </Label>
          <Label font="mono" size={0.15} color="#7f8897" position={[0, 0.386, 0.55]} rotation={[-Math.PI / 2, 0, 0]} letterSpacing={0.12}>
            TW-70B · 84 GB
          </Label>
        </group>
      </Drift>

      {/* ring of token coins */}
      <group rotation={[0.38, 0, -0.16]}>
        <group ref={ring}>
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[3.85, 0.008, 8, 160]} />
            <meshStandardMaterial color="#b6c0cf" roughness={0.5} />
          </mesh>
          <instancedMesh ref={coins} args={[undefined, undefined, COINS]}>
            <cylinderGeometry args={[0.24, 0.24, 0.07, 48]} />
            <meshPhysicalMaterial {...SATIN} metalness={0.2} />
            <instancedBufferAttribute attach="instanceColor" args={[coinColors, 3]} />
          </instancedMesh>
        </group>
      </group>

      <Ground near={near} active={active} y={-2.7} scale={14} opacity={0.32} blur={3.2} far={6} />
    </group>
  );
}
