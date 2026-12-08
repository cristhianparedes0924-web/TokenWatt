// Writes SPEAKER-NOTES.md from src/content.ts (the same text the presenter view shows).
// Usage: npm run notes
import ts from "typescript";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const src = readFileSync(new URL("../src/content.ts", import.meta.url), "utf8");
const js = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText;
const file = join(mkdtempSync(join(tmpdir(), "tw-notes-")), "content.mjs");
writeFileSync(file, js);
const { SLIDES, MISSING } = await import(pathToFileURL(file).href);

const WPM = 150;
const words = (s) => s.replace(/\(→\)/g, "").split(/\s+/).filter(Boolean).length;
const main = SLIDES.filter((s) => !s.appendix);
const talkSec = main.filter((s) => s.id !== "demo").reduce((a, s) => a + (words(s.say) / WPM) * 60, 0);

const DEMO_SEC = 150;
let md = `# TokenWatt: speaker notes\n\n`;
md += `Generated from \`src/content.ts\` by \`npm run notes\`. Press **→** wherever you see ▸.\n\n`;
md += `Spoken script ≈ ${Math.round(talkSec)} s at ${WPM} words/min, plus the 2:30 live demo ≈ ${Math.floor((talkSec + DEMO_SEC) / 60)}:${String(Math.round((talkSec + DEMO_SEC) % 60)).padStart(2, "0")} of 10:00.\n\n`;
if (MISSING.length) md += `> **Still to fill in:** ${MISSING.join("; ")}.\n\n`;
md += `## Before you start\n\n`;
md += `1. Open \`dist/index.html\` in Chrome or Edge, press **F** for fullscreen on the projector and **P** for the presenter view on your laptop.\n`;
md += `2. For the demo: \`cd\` into the project, run \`.venv/bin/tokenwatt sync --offline\`, start Streamlit (\`make app\`) and keep a terminal ready.\n`;
md += `3. Backup if anything fails: \`docs/DEMO.md\` and the screenshots in \`docs/ui/\`.\n\n`;
for (const [i, s] of SLIDES.entries()) {
  const label = s.appendix ? `Q&A backup · ${s.title}` : `${i + 1}. ${s.title}`;
  md += `## ${label}\n\n`;
  md += `*${s.speaker} · ${s.time}${s.steps > 1 ? ` · ${s.steps} reveals` : ""}${s.id === "demo" || s.appendix ? "" : ` · ~${Math.round((words(s.say) / WPM) * 60)} s`}*\n\n`;
  md += s.say.replace(/\s*\(→\)\s*/g, " ▸ ") + "\n\n";
  if (s.tip) md += `> **Tip:** ${s.tip}\n\n`;
}
writeFileSync(new URL("../SPEAKER-NOTES.md", import.meta.url), md);
console.log(`SPEAKER-NOTES.md written (${SLIDES.length} slides, spoken ≈ ${Math.round(talkSec)} s + 2:30 demo)`);
