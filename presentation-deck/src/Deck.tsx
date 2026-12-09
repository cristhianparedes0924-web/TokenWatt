import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { MouseEvent } from "react";
import { World } from "./world/World";
import { Overlay } from "./overlay/Overlay";
import { BREAKEVEN_STOPS, MAIN_SLIDES, SLIDES, TOTAL_STEPS } from "./content";
import { setPeer, useDeck } from "./nav";

function useStageSize() {
  const get = () => {
    const w = Math.min(window.innerWidth, (window.innerHeight * 16) / 9);
    return { w, h: (w * 9) / 16, s: w / 1920 };
  };
  const [size, setSize] = useState(get);
  useEffect(() => {
    const on = () => setSize(get());
    window.addEventListener("resize", on);
    return () => window.removeEventListener("resize", on);
  }, []);
  return size;
}

/** Hides the mouse pointer after a short idle period (projector-friendly). */
function useIdleCursor(ms = 2200) {
  const [idle, setIdle] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  useEffect(() => {
    const wake = () => {
      setIdle(false);
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => setIdle(true), ms);
    };
    wake();
    window.addEventListener("mousemove", wake);
    window.addEventListener("mousedown", wake);
    return () => {
      window.removeEventListener("mousemove", wake);
      window.removeEventListener("mousedown", wake);
      window.clearTimeout(timer.current);
    };
  }, [ms]);
  return idle;
}

/** Small lightning-bolt mark. */
export function Mark({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden style={{ display: "block" }}>
      <defs>
        <linearGradient id="tw-mark" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#4f46e5" />
          <stop offset="1" stopColor="#2563eb" />
        </linearGradient>
      </defs>
      <rect width="24" height="24" rx="6" fill="url(#tw-mark)" />
      <path d="M13.6 3.5 6.8 13.2h4.6l-1.2 7.3 6.9-9.9h-4.7z" fill="#fff" />
    </svg>
  );
}

function useFullscreen() {
  const [on, setOn] = useState(() => !!document.fullscreenElement);
  useEffect(() => {
    const f = () => setOn(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", f);
    return () => document.removeEventListener("fullscreenchange", f);
  }, []);
  const toggle = useCallback(() => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    else document.documentElement.requestFullscreen().catch(() => {});
  }, []);
  return { on, toggle };
}

export function Deck() {
  const openPresenter = useCallback(() => {
    const base = window.location.href.split("#")[0].split("?")[0];
    const w = window.open(`${base}?presenter${window.location.hash}`, "tokenwatt-presenter", "width=1280,height=800");
    if (w) setPeer(w);
  }, []);
  const opts = useMemo(() => ({ onOpenPresenter: openPresenter }), [openPresenter]);
  const deck = useDeck(opts);
  const { slide, step, blank } = deck;
  const cur = SLIDES[slide];

  const [volume, setVolume] = useState(BREAKEVEN_STOPS[0]);
  useEffect(() => {
    if (cur.id === "breakeven") setVolume(BREAKEVEN_STOPS[Math.min(step, BREAKEVEN_STOPS.length - 1)]);
  }, [cur.id, step]);

  // The keyboard hint shows briefly on first open, then gets out of the way.
  const [hint, setHint] = useState(true);
  useEffect(() => {
    const t = window.setTimeout(() => setHint(false), 7000);
    return () => window.clearTimeout(t);
  }, []);
  useEffect(() => {
    if (slide > 0 || step > 0) setHint(false);
  }, [slide, step]);

  const idle = useIdleCursor();
  const size = useStageSize();
  const fs = useFullscreen();

  const onClick = (e: MouseEvent) => {
    const el = e.target as HTMLElement;
    if (el.closest(".interactive")) return;
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (e.clientX - rect.left < rect.width * 0.25) deck.prev();
    else deck.next();
  };

  const done = Math.min(TOTAL_STEPS, SLIDES.slice(0, slide).reduce((a, s) => a + (s.appendix ? 0 : s.steps), 0) + (cur.appendix ? 0 : step + 1));
  const appendixIndex = SLIDES.slice(0, slide + 1).filter((s) => s.appendix).length;
  const counter = cur.appendix ? `Q&A · A${appendixIndex}` : `${String(slide + 1).padStart(2, "0")} / ${String(MAIN_SLIDES).padStart(2, "0")}`;

  return (
    <div className={`viewport ${idle ? "idle" : ""}`}>
      <div className="stage" style={{ width: size.w, height: size.h }} onClick={onClick}>
        <div className="fade-in">
          <Suspense fallback={null}>
            <World slide={slide} step={step} volume={volume} />
          </Suspense>
        </div>
        <div className="vignette" />
        <div className="overlay-root" style={{ transform: `scale(${size.s})` }}>
          <Overlay slide={slide} step={step} volume={volume} setVolume={setVolume} />
          <div className="hud-count">{counter}</div>
          {slide !== 0 && (
            <div className="hud-brand">
              <Mark size={22} /> TokenWatt
            </div>
          )}
          <div className={`hud-hint ${hint ? "" : "gone"}`}>
            <span className="kbd">→</span> next <span className="kbd">←</span> back <span className="kbd">F</span> fullscreen{" "}
            <span className="kbd">P</span> presenter view
          </div>
          <div className="hud-progress" style={{ width: `${(done / TOTAL_STEPS) * 100}%` }} />
        </div>
        {blank && <div className="blank" />}
      </div>
      <button
        type="button"
        className="fs-btn"
        title={fs.on ? "Exit full screen (F)" : "Full screen (F)"}
        aria-label={fs.on ? "Exit full screen" : "Full screen"}
        onClick={(e) => {
          e.stopPropagation();
          fs.toggle();
          (e.currentTarget as HTMLButtonElement).blur();
        }}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          {fs.on ? (
            <path d="M9 3v6H3M15 3v6h6M9 21v-6H3M15 21v-6h6" />
          ) : (
            <path d="M3 9V3h6M21 9V3h-6M3 15v6h6M21 15v6h-6" />
          )}
        </svg>
      </button>
    </div>
  );
}
