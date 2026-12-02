"use client";

import { Fragment, useEffect, useRef, useState } from "react";
import type { Dialogue, DialogueLine } from "@/lib/course";
import { playAudio, playSequence, playerTimeMs, stopSequence } from "@/lib/audio";
import { PlayIcon, ReviewToggle } from "@/components/ItemRow";
import { Figure } from "@/components/Figure";
import { track } from "@/lib/analytics";

type Syl = [string, number, number];

/** Group syllables into words: a syllable whose text ends in a space closes its word. */
function words(sy: Syl[]): Syl[][] {
  const out: Syl[][] = [[]];
  for (const s of sy) {
    out[out.length - 1].push(s);
    if (/\s$/.test(s[0])) out.push([]);
  }
  return out.filter((w) => w.length > 0);
}

/** One line as a subtitle: syllables light up as they are spoken (when timings exist). */
function Subtitle({ line, playing }: { line: DialogueLine; playing: boolean }) {
  const [t, setT] = useState(0);
  const raf = useRef(0);

  useEffect(() => {
    if (!playing || !line.sy) return;
    const tick = () => {
      setT(playerTimeMs());
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf.current);
  }, [playing, line.sy]);

  const time = playing ? t : -1;
  return (
    <p lang="jv" className="line jv text-[1.7rem] leading-tight sm:text-[2.1rem]" data-state={playing ? "playing" : "idle"}>
      {line.sy
        ? words(line.sy).map((w, wi) => (
            // A word's syllables stay together on one line; the space after it can break.
            <Fragment key={wi}>
              <span className="whitespace-nowrap">
                {w.map(([text, start, end], i) => (
                  <span key={i} className="syl" data-on={time >= end ? "past" : time >= start ? "now" : "next"}>{text.trimEnd()}</span>
                ))}
              </span>
              {/\s$/.test(w[w.length - 1][0]) ? " " : ""}
            </Fragment>
          ))
        : <span className="syl" data-on={playing ? "now" : "next"}>{line.jv}</span>}
    </p>
  );
}

export function DialogueScene({ d }: { d: Dialogue }) {
  const [current, setCurrent] = useState(-1);
  const [showEn, setShowEn] = useState(true);
  const [all, setAll] = useState(false);

  // Stop playback when the scene is hidden or left.
  useEffect(() => () => stopSequence(), []);

  const toggleAll = () => {
    if (all) {
      stopSequence();
      setAll(false);
      setCurrent(-1);
      return;
    }
    track("dialogue_play", { id: d.id });
    setAll(true);
    playSequence(d.lines.map((l) => l.a), (i) => {
      setCurrent(i);
      if (i < 0) setAll(false);
    }, d.voices === "generated" ? 0 : 400);
  };

  const playLine = (i: number) => {
    stopSequence();
    setAll(false);
    setCurrent(i);
    playAudio(d.lines[i].a, () => setCurrent(-1));
  };

  const speakers = [...new Set(d.lines.map((l) => l.s).filter(Boolean))] as string[];

  return (
    <section className="scroll-mt-32">
      <h3 className="font-display text-2xl font-bold">{d.title}</h3>
      <p className="mt-1 max-w-prose text-muted">{d.setting}</p>
      {d.image && <Figure pic={d.image} className="mt-4" />}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button type="button" onClick={toggleAll}
          className="inline-flex items-center gap-2 rounded-full bg-accent px-5 py-2.5 text-sm font-bold text-accent-fg hover:brightness-110">
          {all ? "■ Stop" : <><PlayIcon /> Play the scene</>}
        </button>
        <button type="button" onClick={() => setShowEn((v) => !v)} aria-pressed={showEn}
          className="rounded-full border border-line px-4 py-2.5 text-sm font-medium text-muted hover:text-fg">
          English {showEn ? "on" : "off"}
        </button>
      </div>

      <ol className="mt-6 space-y-5">
        {d.lines.map((l, i) => {
          const playing = i === current;
          const who = speakers.indexOf(l.s ?? "");
          return (
            <li key={i} className="group grid grid-cols-[minmax(0,1fr)_auto] gap-x-2">
              <div className="min-w-0 cursor-pointer" onClick={() => playLine(i)}>
                {l.s && (
                  <p className={`text-xs font-bold uppercase tracking-wider ${who === 0 ? "text-accent-strong" : "text-indigo"}`}>{l.s}</p>
                )}
                <Subtitle key={playing ? "on" : "off"} line={l} playing={playing} />
                {showEn && l.en && <p className="mt-0.5 text-base text-muted">{l.en}</p>}
                {l.note && <p className="mt-2 max-w-prose border-l-2 border-line pl-3 text-sm text-muted">{l.note}</p>}
              </div>
              {l.id && <ReviewToggle itemId={l.id} label={l.jv} />}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
