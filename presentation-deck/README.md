# TokenWatt: live 3D presentation

An animated slide deck (React + Three.js) built for **BUS216F** (10-minute team presentation + Q&A). Every slide is a live 3D scene and the camera glides between them.

**Team:** Cristhian Paredes · Juliana Salcedo

| File | What it is |
|---|---|
| `dist/index.html` | **The deck.** One self-contained file that works offline (double-click it, or copy it to a USB stick). |
| `TokenWatt-slides.pdf` | Static PDF, one page per slide in its final state: for submission, printing, or a backup if a PC can't run 3D. |
| `SPEAKER-NOTES.md` | Printable script with timings, the reveal points (▸) and presenter tips. |

## Before presenting

1. `src/content.ts` already includes team names (`TEAM`), speaker assignments (`SPEAKERS`), verified engine numbers, and 10-minute timings.
2. Rebuild after any edit: `npm run build` (deck) and `npm run notes` (speaker notes).
3. Demo prep: in the project folder run `.venv/bin/tokenwatt sync --offline`, start the dashboard with `make app`, and keep a terminal open (see `docs/DEMO.md`).

## Presenting

Open `dist/index.html` in Chrome, Brave, or Edge.

| Key | Action |
|---|---|
| `→` `Space` `PageDown` / click | next (reveals step by step, then the next slide) |
| `←` `PageUp` / click the left quarter | back |
| `1`–`9`, `0` | jump to slide 1–10 |
| `-` | jump to slide 11 (Challenges & what we learned) |
| `=` | jump to slide 12 (Limits & future improvements) |
| `T` | jump to slide 13 (Takeaways) |
| `End` or `M` | jump to the Q&A backup slide (The math) |
| `Home` | jump to slide 1 |
| `F` | fullscreen |
| `P` | presenter view (script, tips, 10:00 timer, slide list) in a second window, kept in sync |
| `B` | black screen |

- Presenter view: press `P`, keep it on your laptop and put the deck on the projector. Next/Back work from either window.
- The break-even slide has a live slider: drag it to answer "what about X tokens a day?".
- The mouse pointer hides itself after two seconds without moving.
- After slide 13 ("Takeaways") there is one Q&A backup slide: **the math** (every formula with a worked example).

## Story (10:00)

| # | Slide | Speaker | Time | Message |
|---|---|---|---|---|
| 1 | TokenWatt | Cristhian Paredes | 0:00–0:30 | Rent the GPU, or pay per token? |
| 2 | The real problem | Cristhian Paredes | 0:30–1:30 | Who has this problem (FinOps/CTO, Engineering, ESG) and why guessing is costly |
| 3 | The dilemma | Cristhian Paredes | 1:30–2:10 | API = linear cost, GPUs = step cost; it depends on memory, load and energy |
| 4 | Approach & design | Cristhian Paredes | 2:10–3:10 | Real data → SQLite → pure-Python engine → CLI + dashboard (MVC) |
| 5 | Rule 1 · Memory | Cristhian Paredes | 3:10–3:45 | 70B INT8 needs 84 GB: a cheap 48 GB GPU is impossible |
| 6 | Rule 2 · Load & cost | Cristhian Paredes | 3:45–4:30 | Break-even at 53.4M tokens/day; a 2nd node resets the race |
| 7 | Rule 3 · Energy | Cristhian Paredes | 4:30–5:00 | 2× H100 NVL: −85.4% energy and still cheaper than the API |
| 8 | AI assistant | Juliana Salcedo | 5:00–5:40 | The LLM only extracts JSON; Python does the math (86.1% / 83.5%) |
| 9 | Quality | Juliana Salcedo | 5:40–6:00 | 226/226 tests, 3 code reviews, AI use attributed |
| 10 | Live demo | Juliana Salcedo | 6:00–8:30 | CLI + Streamlit + AI assistant (2:30 run sheet in `docs/DEMO.md`) |
| 11 | Challenges & what we learned | Juliana Salcedo | 8:30–9:15 | Four real issues from Reviews 1–3 & AI evals, and the lessons learned |
| 12 | Limits & future improvements | Juliana Salcedo | 9:15–9:40 | Snapshot/proxy/grid/eval limits and concrete next improvements |
| 13 | Takeaways | Juliana Salcedo | 9:40–10:00 | Measure the break-even · optimize per watt · LLM reads, Python computes |
| — | Backup: the math | Anyone | Q&A | Every formula with a worked example (`docs/SPEC.md`) |

## Edit

All text, numbers and notes are in `src/content.ts`.

```bash
npm install      # once
npm run dev      # live preview at http://localhost:5180
npm run build    # rebuilds dist/index.html
npm run notes    # rebuilds SPEAKER-NOTES.md
```

Layout: `src/overlay/Overlay.tsx` (2D text), `src/world/stations/*.tsx` (3D scene per slide), `src/world/layout.ts` (camera shots).
