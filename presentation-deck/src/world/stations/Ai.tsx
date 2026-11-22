import { useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { Appear, C, Drift, Flow, Ground, Label, SATIN, type StationProps } from "../common";

const JSON_TEXT = `{
  "model_id": "meta-llama/llama-3.1-70b-instruct",
  "tokens_in_per_day": 20000000,
  "tokens_out_per_day": 5000000
}`;

/** Glass orb with a violet core: the language model. */
function Orb() {
  const core = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    if (core.current) {
      core.current.rotation.y += dt * 0.5;
      core.current.rotation.x += dt * 0.2;
    }
  });
  return (
    <group>
      <mesh>
        <sphereGeometry args={[1.05, 96, 96]} />
        <meshPhysicalMaterial
          color="#f7f5ff"
          transmission={1}
          roughness={0.06}
          thickness={1.4}
          ior={1.42}
          iridescence={0.35}
          iridescenceIOR={1.25}
          clearcoat={1}
          clearcoatRoughness={0.05}
        />
      </mesh>
      <group ref={core}>
        <mesh>
          <icosahedronGeometry args={[0.46, 6]} />
          <meshPhysicalMaterial color={C.violet} {...SATIN} />
        </mesh>
        <mesh rotation={[1.2, 0, 0]}>
          <torusGeometry args={[0.72, 0.022, 12, 96]} />
          <meshPhysicalMaterial color={C.violet} {...SATIN} />
        </mesh>
      </group>
    </group>
  );
}

function PythonMark() {
  const g = useRef<THREE.Group>(null);
  useFrame((s) => {
    if (g.current) g.current.rotation.y = -0.5 + Math.sin(s.clock.elapsedTime * 0.4) * 0.25;
  });
  return (
    <group ref={g} rotation={[0.25, -0.5, 0]}>
      <RoundedBox args={[1.25, 1.25, 1.25]} radius={0.24} smoothness={5} position={[-0.22, 0.22, 0]}>
        <meshPhysicalMaterial color="#3776ab" {...SATIN} />
      </RoundedBox>
      <RoundedBox args={[1.0, 1.0, 1.0]} radius={0.2} smoothness={5} position={[0.38, -0.38, 0.3]}>
        <meshPhysicalMaterial color="#ffd43b" {...SATIN} />
      </RoundedBox>
    </group>
  );
}

export function AiStation({ near, active, step }: StationProps) {
  return (
    <group position={[0, -0.3, 0]}>
      {/* plain-English request */}
      <Drift amp={0.06} speed={0.5}>
        <group position={[-6.1, 0.25, 0]} rotation={[0, 0.22, 0]}>
          <RoundedBox args={[3.7, 2.3, 0.14]} radius={0.14} smoothness={4}>
            <meshPhysicalMaterial color={C.white} {...SATIN} />
          </RoundedBox>
          <mesh position={[1.1, -1.22, -0.0]} rotation={[0, 0, Math.PI / 4]}>
            <boxGeometry args={[0.32, 0.32, 0.12]} />
            <meshPhysicalMaterial color={C.white} {...SATIN} />
          </mesh>
          <Label font="body" size={0.27} color={C.ink2} maxWidth={3.1} lineHeight={1.4} textAlign="left" position={[0, 0, 0.09]}>
            “We get 20M prompt and 5M completion tokens a day on Llama 3.1 70B.”
          </Label>
        </group>
      </Drift>

      {/* LLM */}
      <Flow points={[[-4.15, 0.25, 0], [-3.4, 0.45, 0.3], [-2.75, 0.25, 0]]} color={C.violet} count={3} />
      <group position={[-1.6, 0.25, 0]}>
        <Orb />
        <Label size={0.42} position={[0, -1.6, 0]}>
          LLM
        </Label>
        <Label font="mono" size={0.22} color={C.muted} position={[0, -2.05, 0]}>
          reads the text
        </Label>
      </group>

      {/* JSON */}
      <Flow points={[[-0.45, 0.25, 0], [-0.05, 0.45, 0.3], [0.4, 0.25, 0]]} color={C.indigo} count={3} show={step >= 1} />
      <Appear show={step >= 1} position={[2.75, 0.25, 0]}>
        <RoundedBox args={[4.5, 2.1, 0.14]} radius={0.12} smoothness={4}>
          <meshPhysicalMaterial color={C.white} {...SATIN} />
        </RoundedBox>
        <Label font="mono" size={0.13} color={C.indigoInk} anchorX="left" position={[-2.05, 0.78, 0.09]} letterSpacing={0.06}>
          ExtractedWorkload
        </Label>
        <Label font="mono" size={0.142} color={C.ink2} anchorX="left" textAlign="left" lineHeight={1.55} position={[-2.05, -0.1, 0.09]}>
          {JSON_TEXT}
        </Label>
        <Label font="mono" size={0.22} color={C.muted} position={[0, -1.55, 0]}>
          typed JSON only
        </Label>
      </Appear>

      {/* Python */}
      <Flow points={[[5.05, 0.25, 0], [5.3, 0.45, 0.3], [5.6, 0.25, 0]]} color="#3776ab" count={2} show={step >= 2} />
      <Appear show={step >= 2} position={[6.6, 0.25, 0]}>
        <PythonMark />
        <Label size={0.42} position={[0, -1.6, 0]}>
          Python
        </Label>
        <Label font="mono" size={0.22} color={C.muted} position={[0, -2.05, 0]}>
          does all the math
        </Label>
      </Appear>
      <Appear show={step >= 2} delay={0.35} position={[6.6, 1.85, 0]}>
        <RoundedBox args={[2.5, 0.62, 0.12]} radius={0.12} smoothness={4}>
          <meshPhysicalMaterial color={C.white} {...SATIN} />
        </RoundedBox>
        <Label size={0.34} color={C.amberInk} position={[0, 0, 0.08]}>
          $18.00 / day
        </Label>
      </Appear>

      <Ground near={near} active={active} y={-2.45} scale={24} opacity={0.26} far={7} />
    </group>
  );
}
