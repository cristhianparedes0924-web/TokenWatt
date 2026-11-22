# TokenWatt: live 3D presentation

An animated slide deck (React + Three.js). It moves like normal slides: every slide is a live 3D scene, and the camera glides between them.

| File | What it is |
|---|---|
| `dist/index.html` | **The deck.** One self-contained file that works offline (double-click it, or copy it to a USB stick). |
| `TokenWatt-slides.pdf` | Static PDF, one page per slide in its final state: for submission, printing, or a backup if a PC can't run 3D. |
| `SPEAKER-NOTES.md` | Printable script with timings, the reveal points (▸) and presenter tips. |

## Before presenting

1. Fill in `src/content.ts`: `TEAM` (names under the title), `SPEAKERS` (who presents what) and, if you have it, `M1_FEEDBACK` (adds a reveal on the Quality slide). Empty values are simply hidden.
2. Rebuild: `npm run build` (deck) and `npm run notes` (speaker notes). Regenerate the PDF if you need it updated.
3. Demo prep: in the project folder run `.venv/bin/tokenwatt sync --offline`, start the dashboard with `make app`, keep a terminal open.

## Presenting

Open `dist/index.html` in Chrome or Edge.

| Key | Action |
|---|---|
| `→` `Space` `PageDown` / click | next (reveals step by step, then the next slide) |
| `←` `PageUp` / click the left quarter | back |
| `1`–`9`, `0` | jump to slide 1–10 |
| `End` | jump to the Q&A backup slides |
| `F` | fullscreen |
| `P` | presenter view (script, tips, timer, slide list) in a second window, kept in sync |
| `B` | black screen |

- Presenter view: press `P`, keep it on your laptop and put the deck on the projector. Next/Back work from either window. It also lists anything still missing in `content.ts`.
- The break-even slide has a live slider: drag it to answer "what about X tokens a day?".
- The mouse pointer hides itself after two seconds without moving.
- After "Thank you" there are two Q&A backup slides: **the math** (every formula with a worked example) and **limits & next steps**.

## Story (5:00)

| Slide | Time | Message |
|---|---|---|
| 1. TokenWatt | 0:00 | Rent the GPU, or pay per token? |
| 2. The dilemma | 0:15 | API = linear cost, GPUs = step cost; it depends on memory, load and energy |
| 3. How it works | 0:35 | Real data → SQLite → pure-Python engine → CLI + dashboard (MVC) |
| 4. Rule 1 · Memory | 1:00 | 70B INT8 needs 84 GB: a cheap 48 GB GPU is impossible |
| 5. Rule 2 · Load & cost | 1:20 | Break-even at 53.4M tokens/day; a 2nd node resets the race |
| 6. Rule 3 · Energy | 1:55 | 2× H100 NVL: −85.4% energy and still cheaper than the API |
| 7. AI assistant | 2:20 | The LLM only extracts JSON; Python does the math (86.1% / 83.5%) |
| 8. Quality | 2:45 | 226/226 tests, 3 code reviews, AI use attributed |
| 9. Live demo | 3:00 | CLI + Streamlit (90 s) |
| 10. Takeaways | 4:30 | Measure the break-even · optimize per watt · LLM reads, Python computes |

## Edit

All text, numbers and notes are in `src/content.ts`.

```bash
npm install      # once
npm run dev      # live preview at http://localhost:5180
npm run build    # rebuilds dist/index.html
npm run notes    # rebuilds SPEAKER-NOTES.md
```

Layout: `src/overlay/Overlay.tsx` (2D text), `src/world/stations/*.tsx` (3D scene per slide), `src/world/layout.ts` (camera shots).
