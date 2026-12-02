#!/usr/bin/env python3
"""Trim leading/trailing silence from audio clips and encode as AAC (.m4a).

Decodes with macOS `afconvert`, finds speech by short-window RMS against the clip's peak,
keeps a small pad, and re-encodes. Source files are never modified.

Usage: python3 -I scripts/trim_audio.py <out_dir> <file> [<file> ...]
"""
import array, math, os, subprocess, sys, tempfile, wave

THRESH_DB = -30      # window counts as speech if RMS is within 30 dB of the loudest window
                     # (-38 let ElevenLabs' end-of-clip clicks at ~-55 dBFS count as speech)
WIN_MS = 10
PAD_LEAD_MS = 80
PAD_TAIL_MS = 220


def trim(src, dst):
    with tempfile.TemporaryDirectory() as td:
        raw, cut = os.path.join(td, "in.wav"), os.path.join(td, "cut.wav")
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", src, raw], check=True, capture_output=True)
        w = wave.open(raw)
        ch, sr, sw = w.getnchannels(), w.getframerate(), w.getsampwidth()
        frames = w.readframes(w.getnframes())
        w.close()
        mono = array.array("h", frames)[::ch]
        win = max(1, sr * WIN_MS // 1000)
        rms = [math.sqrt(sum(x * x for x in mono[i:i + win]) / len(mono[i:i + win]) or 1)
               for i in range(0, len(mono), win)]
        peak = max(rms) or 1
        thr = peak * 10 ** (THRESH_DB / 20)
        speech = [i for i, r in enumerate(rms) if r >= thr]
        # drop short isolated bursts (clicks) at either end: < 50 ms and > 300 ms away from the rest
        segs = []
        for i in speech:
            if segs and i - segs[-1][-1] <= 1:
                segs[-1].append(i)
            else:
                segs.append([i])
        gap = 300 // WIN_MS
        while len(segs) > 1 and len(segs[-1]) * WIN_MS < 50 and segs[-1][0] - segs[-2][-1] > gap:
            segs.pop()
        while len(segs) > 1 and len(segs[0]) * WIN_MS < 50 and segs[1][0] - segs[0][-1] > gap:
            segs.pop(0)
        speech = [i for s in segs for i in s]
        if not speech:
            start, end = 0, len(mono)
        else:
            start = max(0, speech[0] * win - sr * PAD_LEAD_MS // 1000)
            end = min(len(mono), (speech[-1] + 1) * win + sr * PAD_TAIL_MS // 1000)
        out = wave.open(cut, "wb")
        out.setnchannels(ch); out.setsampwidth(sw); out.setframerate(sr)
        out.writeframes(frames[start * ch * sw:end * ch * sw])
        out.close()
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        bitrate = "96000" if sr >= 32000 else "48000"   # AAC rejects high bitrates at 22 kHz
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", bitrate, cut, dst], check=True, capture_output=True)
        return len(mono) / sr, (end - start) / sr


if __name__ == "__main__":
    out_dir = sys.argv[1]
    tot_in = tot_out = 0
    for f in sys.argv[2:]:
        dst = os.path.join(out_dir, os.path.splitext(os.path.basename(f))[0] + ".m4a")
        a, b = trim(f, dst)
        tot_in += a; tot_out += b
        print(f"{os.path.basename(f):24} {a:5.2f}s -> {b:5.2f}s")
    print(f"total {tot_in:.1f}s -> {tot_out:.1f}s")
