import { useLayoutEffect } from "react";
import * as THREE from "three";
import { RoundedBox, useTexture } from "@react-three/drei";
import { C, Drift, Ground, SATIN, type StationProps } from "../common";
import dashUrl from "../../assets/dashboard-1440.png";
import assistUrl from "../../assets/assistant-llm-1440.png";

/** A display and a tablet showing the real app. */
export function DemoStation({ near, active }: StationProps) {
  const [dash, assist] = useTexture([dashUrl, assistUrl]);
  useLayoutEffect(() => {
    [dash, assist].forEach((t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 8;
      t.needsUpdate = true;
    });
  }, [dash, assist]);
  return (
    <group position={[2.7, 0.4, 0]}>
      {/* display */}
      <group rotation={[0, -0.24, 0]}>
        <RoundedBox args={[6.25, 4.85, 0.18]} radius={0.12} smoothness={4}>
          <meshPhysicalMaterial color="#e9edf2" {...SATIN} />
        </RoundedBox>
        <mesh position={[0, 0.0, 0.095]}>
          <planeGeometry args={[5.95, 4.55]} />
          <meshBasicMaterial map={dash} toneMapped={false} />
        </mesh>
        <RoundedBox args={[0.55, 1.5, 0.22]} radius={0.06} position={[0, -3.1, -0.25]}>
          <meshStandardMaterial color="#cfd6df" metalness={0.55} roughness={0.32} />
        </RoundedBox>
        <RoundedBox args={[2.6, 0.12, 1.4]} radius={0.05} position={[0, -3.85, -0.2]}>
          <meshStandardMaterial color="#cfd6df" metalness={0.55} roughness={0.32} />
        </RoundedBox>
      </group>
      {/* tablet */}
      <Drift amp={0.06} speed={0.6}>
        <group position={[-3.5, -1.7, 1.6]} rotation={[-0.08, 0.38, 0]}>
          <RoundedBox args={[3.3, 2.15, 0.12]} radius={0.12} smoothness={4}>
            <meshPhysicalMaterial color={C.graphite} {...SATIN} />
          </RoundedBox>
          <mesh position={[0, 0, 0.065]}>
            <planeGeometry args={[3.1, 1.94]} />
            <meshBasicMaterial map={assist} toneMapped={false} />
          </mesh>
        </group>
      </Drift>
      <Ground near={near} active={active} y={-3.93} scale={16} opacity={0.32} far={8} />
    </group>
  );
}
