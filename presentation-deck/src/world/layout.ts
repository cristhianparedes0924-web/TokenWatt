import type { V3 } from "./common";

// Where each slide's 3D set piece lives in the world. The camera flies between them.
// Same order as SLIDES in content.ts (13 main slides + 1 Q&A appendix).
export const STATIONS: V3[] = [
  [0, 0, 0], // 1. title
  [46, 0.8, -6], // 2. problem
  [92, 1, -8], // 3. dilemma
  [138, 1, -10], // 4. data (approach & design)
  [184, 0, 0], // 5. vram
  [230, 0, 0], // 6. break-even
  [276, 1, -8], // 7. esg
  [322, 0, 0], // 8. ai
  [368, 1, -8], // 9. quality
  [414, 0, 0], // 10. demo
  [460, 0.8, -6], // 11. challenges
  [506, 2, -6], // 12. next (limits & future improvements)
  [552, 0, 0], // 13. takeaways
  [598, 2, -6], // Q&A backup: the math
];

export type Shot = { pos: V3; look: V3 };

const S = (pos: V3, look: V3): Shot => ({ pos, look });

// Camera shot per slide (relative to the station), optionally one per step.
export const SHOTS: Shot[][] = [
  [S([0, 1.6, 14], [0, 0.3, 0])], // 1. title
  [S([0, 0.8, 17.5], [0, 0.1, 0])], // 2. problem
  [S([0, 1.0, 16.5], [0, 0.6, 0])], // 3. dilemma
  [S([-0.6, 0.9, 17.5], [-0.5, 0.3, 0]), S([0, 0.9, 17.5], [0, 0.3, 0]), S([0.4, 0.9, 17.5], [0.3, 0.3, 0])], // 4. data
  [S([0.4, 1.3, 17.5], [0.4, 0.5, 0]), S([-1.6, 0.8, 16], [-1.6, 0.1, 0]), S([1.8, 1.3, 17], [1.8, 0.6, 0])], // 5. vram
  [S([-1.0, 1.4, 16], [0.4, 0.2, 0])], // 6. break-even
  [S([-0.5, 1.6, 15.5], [0.3, 0.9, 0]), S([0.8, 1.6, 15.5], [1.2, 0.9, 0])], // 7. esg
  [S([-2.2, 0.8, 16], [-1.8, 0.2, 0]), S([0, 0.8, 16], [0, 0.2, 0]), S([1.4, 0.8, 16.5], [1.1, 0.2, 0]), S([0, 2.0, 18], [0, -0.4, 0])], // 8. ai
  [S([0, 0.8, 15], [0, 0.5, 0])], // 9. quality
  [S([0, 0.4, 14], [0, 0.2, 0])], // 10. demo
  [S([0, 0.6, 17.5], [0, -0.2, 0])], // 11. challenges
  [S([0, 1, 15], [0, 0.6, 0])], // 12. next
  [S([0, 1, 15], [0, 0.6, 0])], // 13. takeaways
  [S([0, 1, 15], [0, 0.6, 0])], // Q&A: math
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
