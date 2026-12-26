# -*- coding: utf-8 -*-
"""
Assembles the final 1280x720 H.264/AAC MP4 video for:
  Class X MIL Odia - ପଦ୍ୟ: ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ (50 MCQs + Teacher Explanation)

Strategy for ultra-fast, razor-sharp, zero-sync-drift rendering:
1. Build ONE exact master audio track (24kHz mono WAV) with sample-accurate placement:
   - Intro chime + Intro voice + short pause
   - For each Q1..Q50:
       * subtle next-question whoosh + Question voice + short pause
       * 3s countdown (tick3 @ +0.0s, tick2 @ +1.0s, tick1 @ +2.0s)
       * reveal chime + Answer+Explanation voice + clean settle pause
   - Outro voice + final chime pad
   Simultaneously record exact segment durations in a frame-accurate FFmpeg concat file!
2. Encode using FFmpeg concat demuxer + libx264 (veryfast, tune=stillimage, yuv420p,
   25fps CFR, +faststart) + AAC 128kbps 44.1kHz stereo audio.
"""
import json
import os
import subprocess
import sys
import time
import numpy as np
import soundfile as sf

sys.path.insert(0, "/home/antigravity/buj_video")
from mcqs_data import MCQS

BASE_DIR = "/home/antigravity/buj_video"
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
SLIDES_DIR = os.path.join(BASE_DIR, "slides")
OUT_MASTER_WAV = os.path.join(BASE_DIR, "master_audio.wav")
CONCAT_TXT = os.path.join(BASE_DIR, "slides_concat.txt")
OUT_MP4 = os.path.join(BASE_DIR, "bande_utkala_janani_50_mcq_teacher.mp4")

SR = 24000


def load_wav(name: str) -> np.ndarray:
    path = os.path.join(AUDIO_DIR, name)
    data, sr = sf.read(path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    assert sr == SR, f"{name}: expected {SR}, got {sr}"
    return data


def mix_at(buf: list, chunk: np.ndarray, overlay: np.ndarray = None, overlay_offset_s: float = 0.0):
    arr = chunk.copy()
    if overlay is not None:
        off = int(round(overlay_offset_s * SR))
        end = min(len(arr), off + len(overlay))
        if end > off:
            arr[off:end] += overlay[: end - off]
    arr = np.clip(arr, -0.98, 0.98)
    buf.append(arr)


def silence(sec: float) -> np.ndarray:
    return np.zeros(int(round(sec * SR)), dtype=np.float32)


def main():
    t0 = time.time()
    print("Building sample-accurate master audio track & timeline...", flush=True)

    sfx_intro = load_wav("sfx_intro.wav")
    sfx_next = load_wav("sfx_next.wav")
    sfx_t3 = load_wav("sfx_tick_3.wav")
    sfx_t2 = load_wav("sfx_tick_2.wav")
    sfx_t1 = load_wav("sfx_tick_1.wav")
    sfx_reveal = load_wav("sfx_reveal.wav")

    audio_chunks = []
    timeline = []  # list of (slide_filename, exact_duration_seconds)

    def push_segment(slide_file: str, wav_arr: np.ndarray):
        audio_chunks.append(np.clip(wav_arr, -0.98, 0.98).astype(np.float32))
        timeline.append((slide_file, len(wav_arr) / float(SR)))

    # 1. INTRO
    intro_voice = load_wav("intro.wav")
    lead = silence(0.9)
    tail = silence(0.8)
    intro_seg = np.concatenate([lead, intro_voice, tail])
    # Overlay soft warm intro chord at t=0.0
    end = min(len(intro_seg), len(sfx_intro))
    intro_seg[:end] += sfx_intro[:end] * 0.75
    push_segment("intro.png", intro_seg)

    # 2. ALL 50 MCQs
    for q in MCQS:
        qid = q["id"]
        q_voice = load_wav(f"q{qid:02d}.wav")
        a_voice = load_wav(f"a{qid:02d}.wav")

        # Ask phase: subtle whoosh + 0.35s lead + question voice + 0.45s breath pause
        ask_seg = np.concatenate([silence(0.35), q_voice, silence(0.45)])
        whoosh_end = min(len(ask_seg), len(sfx_next))
        ask_seg[:whoosh_end] += sfx_next[:whoosh_end] * 0.85
        push_segment(f"q{qid:02d}_ask.png", ask_seg)

        # Countdown phase: 3 exact 1.0s beats (t3, t2, t1)
        for sec_num, sfx in [(3, sfx_t3), (2, sfx_t2), (1, sfx_t1)]:
            beat = silence(1.0)
            b_end = min(len(beat), len(sfx))
            beat[:b_end] += sfx[:b_end] * 0.85
            push_segment(f"q{qid:02d}_t{sec_num}.png", beat)

        # Answer & Explanation phase: reveal chime + 0.32s lead + teacher explanation + 0.9s settle
        ans_seg = np.concatenate([silence(0.32), a_voice, silence(0.90)])
        r_end = min(len(ans_seg), len(sfx_reveal))
        ans_seg[:r_end] += sfx_reveal[:r_end] * 0.75
        push_segment(f"q{qid:02d}_ans.png", ans_seg)

    # 3. OUTRO
    outro_voice = load_wav("outro.wav")
    outro_seg = np.concatenate([silence(0.5), outro_voice, silence(2.2)])
    # Subtle warm closing chord at end of outro speech
    c_start = int(round((0.5 + len(outro_voice) / float(SR) + 0.05) * SR))
    c_end = min(len(outro_seg), c_start + len(sfx_intro))
    outro_seg[c_start:c_end] += sfx_intro[: c_end - c_start] * 0.75
    push_segment("outro.png", outro_seg)

    master = np.concatenate(audio_chunks)
    total_dur = len(master) / float(SR)
    sf.write(OUT_MASTER_WAV, master, SR, subtype="PCM_16")
    print(f"Master audio saved: {total_dur:.2f}s ({total_dur/60:.2f} min), segments={len(timeline)}", flush=True)

    # Write FFmpeg concat demuxer file
    with open(CONCAT_TXT, "w", encoding="utf-8") as f:
        for fname, dur in timeline:
            full_path = os.path.join(SLIDES_DIR, fname)
            f.write(f"file '{full_path}'\n")
            f.write(f"duration {dur:.6f}\n")
        # Repeat last frame (FFmpeg concat quirk)
        f.write(f"file '{os.path.join(SLIDES_DIR, timeline[-1][0])}'\n")

    # Verify all referenced slides exist
    missing = [fn for fn, _ in timeline if not os.path.exists(os.path.join(SLIDES_DIR, fn))]
    if missing:
        raise FileNotFoundError(f"Missing slides: {missing[:5]}")

    # Write timeline JSON for chapter markers / reference
    with open(os.path.join(BASE_DIR, "timeline.json"), "w", encoding="utf-8") as f:
        cursor = 0.0
        rows = []
        for fn, dur in timeline:
            rows.append({"slide": fn, "start": round(cursor, 3), "duration": round(dur, 3)})
            cursor += dur
        json.dump(rows, f, indent=2)

    print("Encoding final 1280x720 MP4 with FFmpeg (libx264 tune=stillimage + AAC)...", flush=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", CONCAT_TXT,
        "-i", OUT_MASTER_WAV,
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "fps=25,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
        "-crf", "23", "-g", "50", "-keyint_min", "25",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart",
        "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-2500:], flush=True)
        raise RuntimeError(f"FFmpeg failed with code {proc.returncode}")

    size_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"DONE! Video written to {OUT_MP4} ({size_mb:.2f} MB) in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
