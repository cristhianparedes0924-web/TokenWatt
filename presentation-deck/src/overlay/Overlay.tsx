import { useEffect, useRef, useState } from "react";
import type { CSSProperties, ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BREAKEVEN_CMD, BREAKEVEN_OUT, COMPARE_CMD, COMPARE_OUT } from "../demoOutput";
import demoDashUrl from "../assets/demo-dashboard-chart.png";
import demoAssistUrl from "../assets/demo-assistant-result.png";
import { BREAKEVEN_MAX, COURSE, M1_FEEDBACK, N, SLIDES, TEAM, costsAt } from "../content";

const EASE = [0.2, 0.8, 0.2, 1] as const;

/** Fades/rises a block in when `show` is true. */
function R({
  show = true,
  delay = 0,
  children,
  style,
  className,
  y = 22,
}: {
  show?: boolean;
  delay?: number;
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
  y?: number;
}) {
  return (
    <motion.div
      className={className}
      style={style}
      initial={{ opacity: 0, y, filter: "blur(6px)" }}
      animate={show ? { opacity: 1, y: 0, filter: "blur(0px)", transition: { delay, duration: 0.8, ease: EASE } } : { opacity: 0, y, filter: "blur(6px)", transition: { duration: 0.3 } }}
      exit={{ opacity: 0, y: -12, filter: "blur(6px)", transition: { duration: 0.28 } }}
    >
      {children}
    </motion.div>
  );
}

/** Headline that reveals word by word. */
function Headline({ text, style, delay = 0.35 }: { text: string; style?: CSSProperties; delay?: number }) {
  const words = text.split(" ");
  return (
    <h1 className="headline" style={style}>
      {words.map((w, i) => (
        <motion.span
          key={i}
          style={{ display: "inline-block", marginRight: "0.24em" }}
          initial={{ opacity: 0, y: 30, filter: "blur(6px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)", transition: { delay: delay + i * 0.06, duration: 0.75, ease: EASE } }}
          exit={{ opacity: 0, y: -20, transition: { duration: 0.25 } }}
        >
          {w}
        </motion.span>
      ))}
    </h1>
  );
}

function Kicker({ children }: { children: ReactNode }) {
  return (
    <R className="kicker" delay={0.25} y={10}>
      {children}
    </R>
  );
}

function useCountUp(target: number, run: boolean, ms = 1400, decimals = 0) {
  const [v, setV] = useState(0);
  const raf = useRef(0);
  useEffect(() => {
    if (!run) {
      setV(0);
      return;
    }
    const t0 = performance.now() + 350;
    const tick = (now: number) => {
      const p = Math.min(1, Math.max(0, (now - t0) / ms));
      const e = 1 - Math.pow(1 - p, 4);
      setV(target * e);
      if (p < 1) raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf.current);
  }, [target, run, ms]);
  return v.toFixed(decimals);
}

const money = (x: number) => `$${x.toFixed(2)}`;
const vol = (v: number) => (Math.abs(v - N.breakEven) < 1e5 ? "53.4M" : `${(v / 1e6).toFixed(v < 10e6 ? 1 : 0)}M`);

/* ------------------------------------------------------------------ */

function TitleSlide() {
  return (
    <div className="layer">
      <R delay={0.3} y={12} className="kicker" style={{ top: 300 }}>
        BUS216F · Final project
      </R>
      <R delay={0.45} style={{ position: "absolute", left: 100, top: 330 }}>
        <div className="grad" style={{ font: "700 188px/1.05 var(--display)", letterSpacing: "-0.055em", paddingBottom: 8 }}>
          TokenWatt
        </div>
      </R>
      <R delay={0.75} style={{ position: "absolute", left: 112, top: 570, font: "500 48px/1.2 var(--display)", letterSpacing: "-0.02em", color: "var(--ink2)" }}>
        Rent the GPU, or pay per token?
      </R>
      <R delay={1.1} style={{ position: "absolute", left: 112, bottom: 120 }}>
        {TEAM.length > 0 && <div style={{ font: "600 30px var(--display)", letterSpacing: "-0.01em" }}>{TEAM.join("  ·  ")}</div>}
        <div className="c-muted" style={{ font: "500 22px var(--body)", marginTop: 10 }}>
          {COURSE}
        </div>
      </R>
    </div>
  );
}

function ProblemSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>The real problem</Kicker>
      <Headline text="Teams guess their LLM infrastructure" style={{ fontSize: 72 }} />
      <R delay={0.7} className="sublead">
        Open-weight models create a recurring spend, hardware sizing, and Scope 2 blind spot
      </R>
      <R show={step >= 1} delay={0.2} className="panel problem-strip">
        <div className="ps-item">
          <span className="ps-num c-amber">2.1×</span>
          <span className="ps-txt">
            <b>cost swing on Llama 70B</b>
            <small>$18.00 API vs. $38.47/day on 4× A100 at 25M tok/day</small>
          </span>
        </div>
        <div className="ps-div" />
        <div className="ps-item">
          <span className="ps-num c-green">85.4%</span>
          <span className="ps-txt">
            <b>electricity &amp; Scope 2 swing</b>
            <small>93.60 vs. 13.65 kWh/day at 200M tok/day</small>
          </span>
        </div>
      </R>
      <R show={step >= 2} delay={0.25} style={{ position: "absolute", left: 0, right: 0, bottom: 54, textAlign: "center" }}>
        <span className="pill cyan">At our volume, pay per token or rent GPUs — and at what carbon cost?</span>
      </R>
    </div>
  );
}

function DilemmaSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <R className="kicker" delay={0.25} y={10} style={{ left: 0, right: 0, textAlign: "center" }}>
        The dilemma
      </R>
      <Headline text="Two ways to run an open model" style={{ left: 0, right: 0, textAlign: "center", fontSize: 64 }} />
      <R show={step >= 2} delay={0.5} style={{ position: "absolute", left: 0, right: 0, bottom: 70, textAlign: "center" }}>
        <span className="pill cyan">It depends on memory, GPU load and energy</span>
      </R>
    </div>
  );
}

function VramSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>Rule 1 · Memory</Kicker>
      <Headline text="Will the model even fit?" />
      <R delay={0.8} className="mono c-muted" style={{ position: "absolute", left: 112, top: 228, fontSize: 30 }}>
        70B params × 1 byte (INT8) × 1.2 = <span className="c-violet">84 GB</span>
      </R>
      <R show={step === 1} style={{ position: "absolute", left: 112, top: 300 }}>
        <span className="pill red">✕ Cheap GPU, impossible job</span>
      </R>
      <R show={step >= 2} style={{ position: "absolute", left: 112, top: 300 }}>
        <span className="pill green">✓ Fits, with room to spare</span>
      </R>
    </div>
  );
}

function DataSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>Approach &amp; design · How it works</Kicker>
      <Headline text="Real data in. Python math out." />
      <R show={step === 1} style={{ position: "absolute", left: 0, right: 0, bottom: 64, textAlign: "center" }}>
        <div style={{ display: "inline-flex", gap: 16, alignItems: "center" }}>
          <span className="chip c-green">VERIFIED</span>
          <span className="chip c-amber">PROXY</span>
          <span className="chip c-red">USER ASSUMPTION</span>
          <span className="c-muted" style={{ font: "500 28px var(--body)", marginLeft: 10 }}>
            every number shows its source
          </span>
        </div>
      </R>
      <R show={step >= 2} style={{ position: "absolute", left: 0, right: 0, bottom: 64, textAlign: "center" }}>
        <span className="pill">
          <span className="c-cyan">Model</span> → <span className="c-violet">Engine</span> → <span className="c-cyan">Views</span>
          <span className="c-muted" style={{ fontSize: 26 }}>· MVC</span>
        </span>
      </R>
    </div>
  );
}

const CAPTIONS = ["Low volume: API wins", "Break-even: 53.4M/day", "A 2nd node resets the race", "Green: renting is cheaper"];

function BreakEvenSlide({ step, volume, setVolume }: { step: number; volume: number; setVolume: (v: number) => void }) {
  const c = costsAt(volume);
  const verdict =
    c.winner === "tie" ? (
      <span className="pill green">Break-even</span>
    ) : c.winner === "api" ? (
      <span className="pill amber">API saves {money(-c.diff)}/day</span>
    ) : (
      <span className="pill cyan">Renting saves {money(c.diff)}/day</span>
    );
  return (
    <div className="layer">
      <Kicker>Rule 2 · GPU load & cost</Kicker>
      <Headline text="When does renting win?" />
      <R delay={0.75} className="sublead">
        Llama 3.1 70B · prompt tokens load a GPU 10× less (w<sub>in</sub> = 0.10)
      </R>
      <R delay={0.6} className="panel readout" style={{ top: 292 }}>
        <div className="vol">
          {vol(volume)}
          <small>tokens / day</small>
        </div>
        <div className="row">
          <span className="lbl">
            <i className="dot c-amber" /> API
          </span>
          <b className="c-amber">{money(c.api)}</b>
        </div>
        <div className="row">
          <span className="lbl">
            <i className="dot c-cyan" /> Rent
            <span className="c-muted" style={{ fontSize: 22 }}>
              {c.nodes} × ({N.nodeLabel})
            </span>
          </span>
          <b className="c-cyan">{money(c.self)}</b>
        </div>
        <div style={{ marginTop: 24 }}>{verdict}</div>
      </R>
      {CAPTIONS.map((t, i) => (
        <R key={i} show={step === i} delay={0.15} style={{ position: "absolute", left: 112, top: 640, width: 460, font: "600 32px/1.25 var(--display)" }}>
          {t}
        </R>
      ))}
      <R delay={0.9} className="panel slider-wrap interactive">
        <label>1M</label>
        <input
          className="vol-slider"
          type="range"
          min={1e6}
          max={BREAKEVEN_MAX}
          step={0.5e6}
          value={volume}
          onChange={(e) => setVolume(Number(e.target.value))}
          aria-label="Tokens per day"
        />
        <label>250M</label>
      </R>
      <R delay={1} className="footnote" style={{ top: 84, bottom: "auto" }}>
        $0.72 per 1M tokens · 80% prompt
        <br />
        one 4× A100 node = $38.47/day
      </R>
    </div>
  );
}

function EsgSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>Rule 3 · Energy & carbon</Kicker>
      <Headline text="Cheaper and cleaner" />
      <R delay={0.75} className="sublead">
        Same workload: 200M tokens a day
      </R>
      <R show={step >= 1} delay={0.5} className="panel" style={{ position: "absolute", left: 112, bottom: 120, padding: "26px 32px" }}>
        <div style={{ font: "700 52px/1 var(--mono)" }}>
          <span className="c-cyan">$121.65</span>
          <span className="c-muted" style={{ fontSize: 30 }}>
            {"  "}vs API{"  "}
          </span>
          <span className="c-amber">$144</span>
        </div>
        <div className="c-muted" style={{ font: "500 28px var(--body)", marginTop: 12 }}>
          per day, and still cheaper than the API
        </div>
      </R>
      <R delay={1} className="footnote">
        Scope 2 · PUE 1.25 · EPA eGRID
        <br />
        H100 speed: MLPerf benchmark proxy
      </R>
    </div>
  );
}

function AiSlide({ step }: { step: number }) {
  const show = step >= 3;
  const cases = useCountUp(N.evalCases, show, 1100);
  const rules = useCountUp(N.rulesAcc, show, 1500, 1);
  const llm = useCountUp(N.llmAcc, show, 1500, 1);
  return (
    <div className="layer">
      <Kicker>AI sizing assistant</Kicker>
      <Headline text="The LLM reads. Python does the math." style={{ fontSize: 72, maxWidth: 1700 }} />
      <R show={show} style={{ position: "absolute", left: 0, right: 0, bottom: 70, display: "flex", justifyContent: "center", gap: 120 }}>
        <div className="stat">
          <div className="n">{cases}</div>
          <div className="l">hand-written test cases</div>
        </div>
        <div className="stat">
          <div className="n c-cyan">{rules}%</div>
          <div className="l">rules engine</div>
        </div>
        <div className="stat">
          <div className="n c-violet">{llm}%</div>
          <div className="l">
            local LLM (Qwen 2.5 3B)
            <div style={{ fontSize: 22, marginTop: 6 }}>incl. {N.fallbackPct}% rules fallback</div>
          </div>
        </div>
      </R>
    </div>
  );
}

function QualitySlide({ step }: { step: number }) {
  const n = useCountUp(N.tests, true, 1800);
  return (
    <div className="layer">
      <Kicker>Engineering quality</Kicker>
      <R delay={0.4} style={{ position: "absolute", left: 104, top: 120 }}>
        <div style={{ font: "700 170px/1 var(--display)", letterSpacing: "-0.05em" }}>
          <span className="c-green">{n}</span>
          <span className="c-muted">/{N.tests}</span>
        </div>
        <div style={{ font: "600 48px var(--display)", marginTop: 6 }}>tests passing</div>
        <div className="c-muted" style={{ font: "500 30px/1.35 var(--body)", marginTop: 12, maxWidth: 740 }}>
          {N.testFiles} test files · {N.reviews} independent code reviews · every AI tool attributed
        </div>
      </R>
      <R show={step >= 1 && M1_FEEDBACK.length > 0} className="panel" style={{ position: "absolute", left: 112, top: 520, width: 860, padding: "28px 34px" }}>
        <div className="mono c-cyan" style={{ fontSize: 22, letterSpacing: "0.16em" }}>
          MILESTONE 1 FEEDBACK → WHAT WE CHANGED
        </div>
        {M1_FEEDBACK.map((f, i) => (
          <div key={i} style={{ marginTop: 20, font: "500 30px/1.3 var(--body)" }}>
            <span className="c-muted">{f.said}</span>
            <span className="c-cyan">{"  →  "}</span>
            <span>{f.did}</span>
          </div>
        ))}
      </R>
    </div>
  );
}

const HILITE = /Daily Cost|API IS CHEAPER|Required VRAM|Financial Break-Even|Parity|^100,000,000|^200,000,000/;

/** A macOS-style window that fills the stage for one demo step. */
function DemoWindow({ show, title, dark, children }: { show: boolean; title: string; dark?: boolean; children: ReactNode }) {
  return (
    <R show={show} delay={0.15} y={30} style={{ position: "absolute", left: 112, top: 40, width: 1640, height: 985 }}>
      <div className={`demo-window${dark ? " dark" : ""}`}>
        <div className="demo-bar">
          <i style={{ background: "#ff5f56" }} />
          <i style={{ background: "#ffbd2e" }} />
          <i style={{ background: "#27c93f" }} />
          <span>{title}</span>
        </div>
        <div className="demo-body">{children}</div>
      </div>
    </R>
  );
}

function Terminal({ cmd, out, step }: { cmd: string; out: string[]; step: boolean }) {
  return (
    <pre className="demo-term">
      <span className="demo-prompt">(.venv) TokenWatt % </span>
      {cmd}
      {"\n"}
      {out.map((l, i) => (
        <motion.span
          key={i}
          className={HILITE.test(l) ? "hl" : /^[=-]{10,}/.test(l) ? "rule" : undefined}
          initial={{ opacity: 0 }}
          animate={step ? { opacity: 1, transition: { delay: 0.9 + i * 0.025, duration: 0.2 } } : { opacity: 0 }}
        >
          {l + "\n"}
        </motion.span>
      ))}
    </pre>
  );
}

function DemoSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <R show={step === 0} delay={0.3} style={{ position: "absolute", left: 112, top: 330 }}>
        <span className="pill red" style={{ fontSize: 30 }}>
          <motion.i className="dot" animate={{ opacity: [1, 0.25, 1] }} transition={{ duration: 1.2, repeat: Infinity }} /> LIVE
        </span>
      </R>
      <R show={step === 0} delay={0.45} style={{ position: "absolute", left: 104, top: 420, font: "700 150px/1 var(--display)", letterSpacing: "-0.05em" }}>
        Demo
      </R>
      <R show={step === 0} delay={0.7} className="sub" style={{ position: "absolute", left: 112, top: 600 }}>
        CLI · Dashboard · AI assistant
      </R>
      <DemoWindow show={step === 1} title="Terminal — tokenwatt compare" dark>
        <Terminal cmd={COMPARE_CMD} out={COMPARE_OUT} step={step === 1} />
      </DemoWindow>
      <DemoWindow show={step === 2} title="Terminal — tokenwatt breakeven" dark>
        <Terminal cmd={BREAKEVEN_CMD} out={BREAKEVEN_OUT} step={step === 2} />
      </DemoWindow>
      <DemoWindow show={step === 3} title="localhost:8501 — TokenWatt dashboard">
        <img src={demoDashUrl} alt="TokenWatt dashboard: cost by daily volume" className="demo-shot" />
      </DemoWindow>
      <DemoWindow show={step === 4} title="localhost:8501 — Sizing assistant (AI)">
        <img src={demoAssistUrl} alt="TokenWatt AI sizing assistant result" className="demo-shot" />
      </DemoWindow>
    </div>
  );
}

const TAKEAWAYS = [
  { h: "Measure the break\u2011even", p: "Don't guess. For a 70B model: ~53M tokens a day.", c: "c-amber", x: 437 },
  { h: "Optimize per watt", p: "The CFO and the ESG team both win.", c: "c-green", x: 960 },
  { h: "LLM reads, Python computes", p: "No hallucinated math.", c: "c-violet", x: 1483 },
];

function TakeawaysSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <R show={step < 3} className="kicker" style={{ left: 0, right: 0, textAlign: "center" }} y={10}>
        Takeaways
      </R>
      <R show={step >= 3} style={{ position: "absolute", left: 0, right: 0, top: 70, textAlign: "center" }}>
        <div className="grad" style={{ font: "700 120px/1.08 var(--display)", letterSpacing: "-0.05em" }}>
          Thank you
        </div>
        <div style={{ font: "500 44px var(--display)", marginTop: 14 }}>Questions?</div>
      </R>
      {TAKEAWAYS.map((t, i) => (
        <R key={i} show={step >= i} delay={0.35} className="panel card" style={{ left: t.x - 235, top: 640 }}>
          <div className={`num ${t.c}`}>0{i + 1}</div>
          <h3>{t.h}</h3>
          <p>{t.p}</p>
        </R>
      ))}
    </div>
  );
}

const FORMULAS = [
  { h: "Memory", f: ["VRAM = params × bytes × 1.2"], p: "70B × 1 byte (INT8) × 1.2 = 84 GB" },
  { h: "GPU load", f: ["load = 0.10 × prompt + output"], p: "20M + 5M tokens → 7M eq-tokens a day" },
  { h: "Node capacity", f: ["cap = tok/s × 86,400 × util"], p: "580 × 86,400 × 0.5 = 25.06M a day" },
  { h: "Self-host cost", f: ["nodes = ⌈load ÷ cap⌉", "$/day = nodes × $/hr × 24"], p: "1 × $1.603 × 24 = $38.47 a day" },
  { h: "Break-even", f: ["V* = node $/day ÷ API $/token"], p: "$38.47 ÷ $0.72 per 1M = 53.4M a day" },
  { h: "Energy & CO2", f: ["kWh = GPUs × kW × LF × 24 × PUE", "CO2 = kWh × grid factor"], p: "4 × 0.4 × 0.65 × 24 × 1.25 = 31.2 kWh" },
];

function MathSlide() {
  return (
    <div className="layer">
      <Kicker>Backup · The math</Kicker>
      <Headline text="Every number, one formula" />
      <R delay={0.7} className="sublead">
        Pure Python · docs/SPEC.md · “Show the math” in the dashboard
      </R>
      <div className="formula-grid">
        {FORMULAS.map((x, i) => (
          <R key={x.h} delay={0.5 + i * 0.06} className="panel formula">
            <h4>{x.h}</h4>
            {x.f.map((l) => (
              <code key={l}>{l}</code>
            ))}
            <p>{x.p}</p>
          </R>
        ))}
      </div>
    </div>
  );
}

const CHALLENGES = [
  {
    num: "01",
    h: "Infeasible GPUs looked cheap",
    c: "c-red",
    prob: "Early break-even quoted savings on a 48 GB GPU for an 84 GB model.",
    learn: "Enforce hard VRAM feasibility before pricing any node.",
  },
  {
    num: "02",
    h: "Load mix & messy API data",
    c: "c-amber",
    prob: "Equal token weights over-sized clusters; malformed or expired offers leaked in.",
    learn: "Model w_in = 0.10, snapshot offers cleanly, and tag provenance.",
  },
  {
    num: "03",
    h: "LLMs hallucinate math & prose",
    c: "c-violet",
    prob: "Small LLMs invented numbers; unseen review3 phrasing broke rules (0/10).",
    learn: "Lock LLM to typed JSON, keep all math in Python, test blind.",
  },
  {
    num: "04",
    h: "CLI and dashboard drift",
    c: "c-cyan",
    prob: "Separate offer and benchmark helpers gave conflicting answers across views.",
    learn: "One shared engine + offer selector, guarded by 226 tests.",
  },
];

function ChallengesSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>Challenges &amp; learnings</Kicker>
      <Headline text="What broke — and what we learned" style={{ fontSize: 70 }} />
      <R delay={0.7} className="sublead">
        Four real engineering issues surfaced across 3 independent code reviews &amp; 6 AI eval suites
      </R>
      <div className="challenge-grid">
        {CHALLENGES.map((item, i) => (
          <R key={item.num} show={step >= i} delay={0.18} className="panel challenge-card">
            <div className={`num ${item.c}`}>{item.num}</div>
            <h3>{item.h}</h3>
            <p className="prob">{item.prob}</p>
            <p className="learn">
              <b>Learned: </b>
              {item.learn}
            </p>
          </R>
        ))}
      </div>
    </div>
  );
}

function NextSlide({ step }: { step: number }) {
  return (
    <div className="layer">
      <Kicker>Limits &amp; future improvements</Kicker>
      <Headline text="Known limits &amp; what comes next" style={{ fontSize: 72 }} />
      <div className="cols">
        <R delay={0.45} className="panel">
          <h4 className="c-amber">Known limits</h4>
          <ul>
            <li>Prices default to our {N.snapshotDate} snapshot; <span className="mono">tokenwatt sync</span> refreshes them live.</li>
            <li>Some throughput numbers are benchmark proxies, explicitly labelled as such.</li>
            <li>Energy assumes target utilization; CO2 uses EPA grid averages (Scope 2).</li>
            <li>The 79 AI test cases are hand-written; 20 were used for dev tuning (59 held out).</li>
          </ul>
        </R>
        <R show={step >= 1} delay={0.2} className="panel">
          <h4 className="c-green">Future improvements</h4>
          <ul>
            <li>Rank GPU offers by total daily cost rather than hourly price alone.</li>
            <li>Filter strictly to offers that are rentable and verified right now.</li>
            <li>Measure real throughput on rented GPUs to replace proxy benchmarks.</li>
            <li>Expand a fresh, untouched production test set for the AI assistant.</li>
          </ul>
        </R>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */

export function Overlay({
  slide,
  step,
  volume,
  setVolume,
}: {
  slide: number;
  step: number;
  volume: number;
  setVolume: (v: number) => void;
}) {
  const id = SLIDES[slide].id;
  return (
    <AnimatePresence mode="wait">
      <motion.div key={id} className="layer" exit={{ opacity: 0, transition: { duration: 0.3 } }}>
        {id === "title" && <TitleSlide />}
        {id === "problem" && <ProblemSlide step={step} />}
        {id === "dilemma" && <DilemmaSlide step={step} />}
        {id === "data" && <DataSlide step={step} />}
        {id === "vram" && <VramSlide step={step} />}
        {id === "breakeven" && <BreakEvenSlide step={step} volume={volume} setVolume={setVolume} />}
        {id === "esg" && <EsgSlide step={step} />}
        {id === "ai" && <AiSlide step={step} />}
        {id === "quality" && <QualitySlide step={step} />}
        {id === "demo" && <DemoSlide step={step} />}
        {id === "challenges" && <ChallengesSlide step={step} />}
        {id === "next" && <NextSlide step={step} />}
        {id === "takeaways" && <TakeawaysSlide step={step} />}
        {id === "math" && <MathSlide />}
      </motion.div>
    </AnimatePresence>
  );
}
