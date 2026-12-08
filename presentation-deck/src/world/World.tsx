import { Suspense, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, PerformanceMonitor } from "@react-three/drei";
import { easing } from "maath";
import { C } from "./common";
import { STATIONS, shotFor } from "./layout";
import { TitleStation } from "./stations/Title";
import { ProblemStation } from "./stations/Problem";
import { DilemmaStation } from "./stations/Dilemma";
import { VramStation } from "./stations/Vram";
import { DataStation } from "./stations/Data";
import { BreakEvenStation } from "./stations/BreakEven";
import { EsgStation } from "./stations/Esg";
import { AiStation } from "./stations/Ai";
import { QualityStation } from "./stations/Quality";
import { DemoStation } from "./stations/Demo";
import { ChallengesStation } from "./stations/Challenges";
import { TakeawaysStation } from "./stations/Takeaways";
import { BlankStation } from "./stations/Blank";

function CameraRig({ slide, step }: { slide: number; step: number }) {
  const { camera, pointer } = useThree();
  const look = useRef(new THREE.Vector3(...shotFor(slide, step).look));
  const target = useMemo(() => new THREE.Vector3(), []);
  const lookTarget = useMemo(() => new THREE.Vector3(), []);
  const first = useRef(true);
  useFrame((state, dt) => {
    const shot = shotFor(slide, step);
    const t = state.clock.elapsedTime;
    target.set(...shot.pos);
    lookTarget.set(...shot.look);
    // very slow breathing + a hint of mouse parallax
    target.x += Math.sin(t * 0.16) * 0.12 + pointer.x * 0.18;
    target.y += Math.sin(t * 0.13) * 0.08 + pointer.y * 0.1;
    // gentle arc while travelling between slides
    const dist = camera.position.distanceTo(target);
    target.y += Math.min(dist * 0.07, 3);
    if (first.current) {
      camera.position.copy(target);
      look.current.copy(lookTarget);
      first.current = false;
    }
    easing.damp3(camera.position, target, 0.9, dt);
    easing.damp3(look.current, lookTarget, 0.75, dt);
    camera.lookAt(look.current);
  });
  return null;
}

// Same order as SLIDES in content.ts.
const STATION_COMPONENTS = [
  TitleStation,
  ProblemStation,
  DilemmaStation,
  DataStation,
  VramStation,
  BreakEvenStation,
  EsgStation,
  AiStation,
  QualityStation,
  DemoStation,
  ChallengesStation,
  BlankStation,
  TakeawaysStation,
  BlankStation,
];

export function World({ slide, step, volume }: { slide: number; step: number; volume: number }) {
  // Lower the resolution on slow GPUs (laptop integrated graphics), raise it again when there is headroom.
  const [dpr, setDpr] = useState(1.5);
  return (
    <Canvas
      className="canvas-layer"
      dpr={dpr}
      camera={{ fov: 40, near: 0.1, far: 300, position: [0, 2, 16] }}
      gl={{ antialias: true, powerPreference: "high-performance" }}
      onCreated={({ gl }) => {
        gl.toneMapping = THREE.NeutralToneMapping;
        gl.toneMappingExposure = 1.0;
      }}
      fallback={<div className="no-webgl">3D needs WebGL. The slides still work.</div>}
    >
      <PerformanceMonitor onDecline={() => setDpr(1)} onIncline={() => setDpr(Math.min(window.devicePixelRatio || 1, 1.75))} />
      <color attach="background" args={[C.bg]} />
      <fog attach="fog" args={[C.bg, 30, 80]} />

      {/* soft studio lighting */}
      <hemisphereLight args={["#ffffff", "#dde3ec", 0.85]} />
      <directionalLight position={[6, 12, 9]} intensity={1.35} />
      <directionalLight position={[-9, 5, -4]} intensity={0.45} color="#e0e7ff" />
      <Environment resolution={256} frames={1}>
        <Lightformer form="rect" intensity={2.4} position={[0, 9, 3]} scale={[16, 10, 1]} />
        <Lightformer form="rect" intensity={1.6} position={[-9, 3, 7]} scale={[7, 9, 1]} />
        <Lightformer form="rect" intensity={1.2} position={[9, 2, 6]} scale={[7, 7, 1]} />
        <Lightformer form="rect" intensity={0.7} color="#dbe4ff" position={[0, 2, -12]} scale={[24, 8, 1]} />
        <Lightformer form="rect" intensity={0.5} color="#fff4e0" position={[0, -6, 4]} scale={[20, 4, 1]} />
      </Environment>

      {STATION_COMPONENTS.map((Comp, i) => {
        const near = Math.abs(slide - i) <= 1;
        return (
          <group key={i} position={STATIONS[i]} visible={near}>
            <Suspense fallback={null}>
              <Comp active={slide === i} near={near} step={slide === i ? step : i < slide ? 99 : 0} volume={volume} />
            </Suspense>
          </group>
        );
      })}

      <CameraRig slide={slide} step={step} />
    </Canvas>
  );
}
