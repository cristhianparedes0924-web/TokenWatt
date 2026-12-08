import { Fragment, useEffect, useState } from "react";
import { MISSING, SLIDES } from "./content";
import { useDeck } from "./nav";

const fmt = (ms: number) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};

/** Renders the script with each (→) as a visible "press next" marker. */
function Script({ text }: { text: string }) {
  const parts = text.split("(→)");
  return (
    <>
      {parts.map((p, i) => (
        <Fragment key={i}>
          {i > 0 && (
            <span style={{ color: "var(--accent)", fontWeight: 700 }} title="press next">
              {" "}
              ▸{" "}
            </span>
          )}
          {p.trim()}
        </Fragment>
      ))}
    </>
  );
}

/** Speaker view: script, tips, timer, slide list. Stays in sync with the audience window. */
export function Presenter() {
  const deck = useDeck();
  const { slide, step } = deck;
  const cur = SLIDES[slide];
  const nextSlide = SLIDES[slide + 1];
  const [t0, setT0] = useState<number | null>(null);
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    if ((slide > 0 || step > 0) && t0 === null) setT0(Date.now());
  }, [slide, step, t0]);
  useEffect(() => {
    document.title = "TokenWatt · presenter";
  }, []);
  const elapsed = t0 ? now - t0 : 0;
  const firstAppendix = SLIDES.findIndex((s) => s.appendix);
  return (
    <div className="presenter">
      <header>
        {MISSING.length > 0 && <div className="missing">Still to fill in before presenting: {MISSING.join(" · ")}</div>}
        <h1>
          {cur.appendix ? "Q&A · " : `${slide + 1}. `}
          {cur.title}
        </h1>
        <span className="steps-dots">
          {Array.from({ length: cur.steps }, (_, i) => (
            <i key={i} className={i <= step ? "on" : ""} />
          ))}
        </span>
        <span>
          {cur.speaker} · {cur.time}
        </span>
      </header>
      <div className="panel notes">
        <Script text={cur.say} />
        {cur.tip && (
          <div className="tip">
            <b>Tip · </b>
            {cur.tip}
          </div>
        )}
      </div>
      <aside>
        <div className={`panel timer ${elapsed > 10 * 60 * 1000 ? "over" : ""}`}>
          {fmt(elapsed)}
          <small>
            of 10:00 ·{" "}
            <a
              href="#"
              style={{ color: "inherit" }}
              onClick={(e) => {
                e.preventDefault();
                setT0(Date.now());
              }}
            >
              reset
            </a>
          </small>
        </div>
        <div className="panel list">
          {SLIDES.map((s, i) => (
            <Fragment key={s.id}>
              {i === firstAppendix && <div className="sep">Q&A backup</div>}
              <button className={i === slide ? "on" : ""} onClick={() => deck.goTo(i)}>
                <span>
                  {s.appendix ? "" : `${i + 1}. `}
                  {s.title}
                </span>
                <span>{s.time}</span>
              </button>
            </Fragment>
          ))}
        </div>
      </aside>
      <footer>
        <button onClick={deck.prev}>← Back</button>
        <button onClick={deck.next}>Next →</button>
        <button onClick={deck.toggleBlank}>Black screen (B)</button>
        <span className="next-up">
          {step < cur.steps - 1 ? `Next: reveal ${step + 2} of ${cur.steps}` : nextSlide ? `Next slide: ${nextSlide.title}` : "Last slide"}
        </span>
      </footer>
    </div>
  );
}
