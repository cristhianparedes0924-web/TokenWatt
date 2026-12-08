import { useCallback, useEffect, useRef, useState } from "react";
import { SLIDES } from "./content";

export type DeckState = { slide: number; step: number; blank: boolean };

const CHANNEL = "tokenwatt-deck";
const ME = Math.random().toString(36).slice(2);

// Deck and presenter windows stay in sync over BroadcastChannel, with
// window.postMessage to the opener/child as a fallback (file:// pages).
let bc: BroadcastChannel | null = null;
try {
  bc = new BroadcastChannel(CHANNEL);
} catch {
  bc = null;
}
let peer: Window | null = typeof window !== "undefined" ? window.opener : null;
export function setPeer(w: Window | null) {
  peer = w;
}

function send(state: DeckState) {
  const msg = { tw: CHANNEL, from: ME, state };
  try {
    bc?.postMessage(msg);
  } catch {
    /* ignore */
  }
  try {
    if (peer && !peer.closed) peer.postMessage(msg, "*");
  } catch {
    /* ignore */
  }
}

function parseHash(): DeckState {
  const m = window.location.hash.match(/^#\/(\d+)(?:\/(\d+))?/);
  if (!m) return { slide: 0, step: 0, blank: false };
  const slide = clamp(Number(m[1]) - 1, 0, SLIDES.length - 1);
  const step = clamp(Number(m[2] ?? 1) - 1, 0, SLIDES[slide].steps - 1);
  return { slide, step, blank: false };
}

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, Number.isFinite(v) ? v : lo));

export function useDeck(opts: { onOpenPresenter?: () => void } = {}) {
  const [state, setState] = useState<DeckState>(parseHash);
  const stateRef = useRef(state);
  stateRef.current = state;

  const commit = useCallback((next: DeckState, broadcast = true) => {
    setState(next);
    window.history.replaceState(null, "", `#/${next.slide + 1}/${next.step + 1}`);
    if (broadcast) send(next);
  }, []);

  const next = useCallback(() => {
    const { slide, step } = stateRef.current;
    if (step < SLIDES[slide].steps - 1) commit({ slide, step: step + 1, blank: false });
    else if (slide < SLIDES.length - 1) commit({ slide: slide + 1, step: 0, blank: false });
  }, [commit]);

  const prev = useCallback(() => {
    const { slide, step } = stateRef.current;
    if (step > 0) commit({ slide, step: step - 1, blank: false });
    else if (slide > 0) commit({ slide: slide - 1, step: SLIDES[slide - 1].steps - 1, blank: false });
  }, [commit]);

  const goTo = useCallback(
    (slide: number, step = 0) => commit({ slide: clamp(slide, 0, SLIDES.length - 1), step, blank: false }),
    [commit],
  );

  const toggleBlank = useCallback(() => commit({ ...stateRef.current, blank: !stateRef.current.blank }), [commit]);

  // Remote updates from the other window.
  useEffect(() => {
    const onMsg = (data: unknown) => {
      const d = data as { tw?: string; from?: string; state?: DeckState };
      if (!d || d.tw !== CHANNEL || d.from === ME || !d.state) return;
      if (d.state.slide === -1) {
        send(stateRef.current); // a window asked for the current state
        return;
      }
      commit(d.state, false);
    };
    const onWindowMsg = (e: MessageEvent) => onMsg(e.data);
    if (bc) bc.onmessage = (e) => onMsg(e.data);
    window.addEventListener("message", onWindowMsg);
    // Ask any open window for its state (so a late-opened presenter view syncs).
    try {
      const hello = { tw: CHANNEL, from: ME, state: { slide: -1, step: 0, blank: false } };
      bc?.postMessage(hello);
      if (peer) peer.postMessage(hello, "*");
    } catch {
      /* ignore */
    }
    return () => window.removeEventListener("message", onWindowMsg);
  }, [commit]);

  // Keyboard: arrows / space / clicker keys, digits jump, F fullscreen, B blank, P presenter.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA")) {
        if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
        if (t.getAttribute("type") === "range") return; // let the slider use arrows
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const k = e.key;
      if (k === "ArrowRight" || k === "ArrowDown" || k === "PageDown" || k === " " || k === "Enter") {
        e.preventDefault();
        next();
      } else if (k === "ArrowLeft" || k === "ArrowUp" || k === "PageUp" || k === "Backspace") {
        e.preventDefault();
        prev();
      } else if (k === "Home") goTo(0);
      else if (k === "End" || k === "m" || k === "M") goTo(SLIDES.length - 1, SLIDES[SLIDES.length - 1].steps - 1);
      else if (/^[0-9]$/.test(k)) goTo(k === "0" ? 9 : Number(k) - 1);
      else if (k === "-") goTo(10);
      else if (k === "=") goTo(11);
      else if (k === "t" || k === "T") goTo(12);
      else if (k === "f" || k === "F") {
        if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
        else document.documentElement.requestFullscreen().catch(() => {});
      } else if (k === "b" || k === "B" || k === ".") toggleBlank();
      else if ((k === "p" || k === "P") && opts.onOpenPresenter) opts.onOpenPresenter();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, prev, goTo, toggleBlank, opts]);

  return { ...state, next, prev, goTo, toggleBlank };
}
