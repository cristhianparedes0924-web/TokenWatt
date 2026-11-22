import type { V3 } from "./common";

// Where each slide's 3D set piece lives in the world. The camera flies between them.
export const STATIONS: V3[] = [
  [0, 0, 0], // title
  [46, 1, -8], // dilemma
  [92, 1, -10], // data
  [138, 0, 0], // vram
  [184, 0, 0], // break-even
  [230, 1, -8], // esg
  [276, 0, 0], // ai
  [322, 1, -8], // quality
  [368, 0, 0], // demo
  [414, 0, 0], // takeaways
  [460, 2, -6], // backup: the math
  [506, 2, -6], // backup: limits
];

export type Shot = { pos: V3; look: V3 };

const S = (pos: V3, look: V3): Shot => ({ pos, look });

// Camera shot per slide (relative to the station), optionally one per step.
export const SHOTS: Shot[][] = [
  [S([0, 1.6, 14], [0, 0.3, 0])],
  [S([0, 1.0, 16.5], [0, 0.6, 0])],
  [S([-0.6, 0.9, 17.5], [-0.5, 0.3, 0]), S([0, 0.9, 17.5], [0, 0.3, 0]), S([0.4, 0.9, 17.5], [0.3, 0.3, 0])],
  [S([0.4, 1.3, 17.5], [0.4, 0.5, 0]), S([-1.6, 0.8, 16], [-1.6, 0.1, 0]), S([1.8, 1.3, 17], [1.8, 0.6, 0])],
  [S([-1.0, 1.4, 16], [0.4, 0.2, 0])],
  [S([-0.5, 1.6, 15.5], [0.3, 0.9, 0]), S([0.8, 1.6, 15.5], [1.2, 0.9, 0])],
  [S([-2.2, 0.8, 16], [-1.8, 0.2, 0]), S([0, 0.8, 16], [0, 0.2, 0]), S([1.4, 0.8, 16.5], [1.1, 0.2, 0]), S([0, 2.0, 18], [0, -0.4, 0])],
  [S([0, 0.8, 15], [0, 0.5, 0])],
  [S([0, 0.4, 14], [0, 0.2, 0])],
  [S([0, 1, 15], [0, 0.6, 0])],
  [S([0, 1, 15], [0, 0.6, 0])],
  [S([0, 1, 15], [0, 0.6, 0])],
];

export function shotFor(slide: number, step: number): Shot {
  const list = SHOTS[slide];
  const s = list[Math.min(step, list.length - 1)];
  const o = STATIONS[slide];
  return {
    pos: [o[0] + s.pos[0], o[1] + s.pos[1], o[2] + s.pos[2]],
    look: [o[0] + s.look[0], o[1] + s.look[1], o[2] + s.look[2]],
  };
}
