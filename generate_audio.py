# -*- coding: utf-8 -*-
"""
Generates all Odia teacher narration clips (intro, 50x Q, 50x A, outro)
using sulabhkatiyar/indic-tiny-tts-odia (ONNX, male teacher voice, 24 kHz)
plus subtle procedural marimba ticks & answer-reveal chimes.
"""
import json
import os
import sys
import time
import numpy as np
import soundfile as sf

MODEL_DIR = "/home/antigravity/.cache/huggingface/hub/models--sulabhkatiyar--indic-tiny-tts-odia/snapshots/e1791a9da17c5f9c53128823b1b3d2b4046525bf"
sys.path.insert(0, MODEL_DIR)
sys.path.insert(0, "/home/antigravity/buj_video")

from indic_tiny_tts import TinyTTSOnnx
from mcqs_data import (
    MCQS,
    INTRO_TTS,
    OUTRO_TTS,
    build_question_tts,
    build_answer_tts,
)

SR = 24000
AUDIO_DIR = "/home/antigravity/buj_video/audio"
os.makedirs(AUDIO_DIR, exist_ok=True)


def normalize_audio(wav: np.ndarray, target_rms: float = 0.14, peak_limit: float = 0.92) -> np.ndarray:
    wav = np.asarray(wav, dtype=np.float32)
    rms = np.sqrt(np.mean(wav ** 2)) + 1e-8
    wav = wav * (target_rms / rms)
    peak = np.max(np.abs(wav))
    if peak > peak_limit:
        wav = wav * (peak_limit / peak)
    return wav


def make_tick(freq=660.0, dur=0.14) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 32.0) * (1 - np.exp(-t * 400.0))
    sig = 0.30 * (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 2 * freq * t)) * env
    return sig.astype(np.float32)


def make_reveal_chime() -> np.ndarray:
    dur = 0.85
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = np.zeros_like(t)
    notes = [(523.25, 0.00, 0.16), (659.25, 0.09, 0.16), (783.99, 0.18, 0.20)]
    for freq, start, amp in notes:
        mask = t >= start
        dt = t[mask] - start
        env = np.exp(-dt * 4.8) * (1 - np.exp(-dt * 180.0))
        sig[mask] += amp * (
            np.sin(2 * np.pi * freq * dt) + 0.2 * np.sin(2 * np.pi * 2 * freq * dt)
        ) * env
    peak = np.max(np.abs(sig)) + 1e-8
    if peak > 0.55:
        sig = sig * (0.55 / peak)
    return sig.astype(np.float32)


def make_intro_chime() -> np.ndarray:
    dur = 1.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = np.zeros_like(t)
    # Warm gentle chord (Sa - Pa - Sa, Odia classical resonance: C4, G4, C5, E5)
    notes = [(261.63, 0.0, 0.13), (392.00, 0.10, 0.11), (523.25, 0.22, 0.12), (659.25, 0.36, 0.09)]
    for freq, start, amp in notes:
        mask = t >= start
        dt = t[mask] - start
        env = np.exp(-dt * 2.2) * (1 - np.exp(-dt * 45.0))
        sig[mask] += amp * (
            np.sin(2 * np.pi * freq * dt) + 0.18 * np.sin(2 * np.pi * 2 * freq * dt)
        ) * env
    return np.clip(sig, -0.6, 0.6).astype(np.float32)


def make_question_whoosh() -> np.ndarray:
    dur = 0.28
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 420.0 + 180.0 * (t / dur)
    env = np.sin(np.pi * t / dur) ** 1.5
    sig = 0.12 * np.sin(2 * np.pi * np.cumsum(freq) / SR) * env
    return sig.astype(np.float32)


def main():
    t_start = time.time()
    print("Loading TinyTTSOnnx (Odia male teacher voice)...", flush=True)
    tts = TinyTTSOnnx.from_pretrained(MODEL_DIR)

    # Save procedural SFX
    sf.write(os.path.join(AUDIO_DIR, "sfx_tick_3.wav"), make_tick(620.0), SR)
    sf.write(os.path.join(AUDIO_DIR, "sfx_tick_2.wav"), make_tick(690.0), SR)
    sf.write(os.path.join(AUDIO_DIR, "sfx_tick_1.wav"), make_tick(780.0), SR)
    sf.write(os.path.join(AUDIO_DIR, "sfx_reveal.wav"), make_reveal_chime(), SR)
    sf.write(os.path.join(AUDIO_DIR, "sfx_intro.wav"), make_intro_chime(), SR)
    sf.write(os.path.join(AUDIO_DIR, "sfx_next.wav"), make_question_whoosh(), SR)

    durations = {}

    def synth_item(key: str, text: str, speed: float = 0.96, seed: int = 42):
        out_path = os.path.join(AUDIO_DIR, f"{key}.wav")
        if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
            data, sr = sf.read(out_path)
            dur = len(data) / float(sr)
            durations[key] = round(dur, 4)
            return dur
        wav = tts.synthesize(text, voice="male", speed=speed, seed=seed)
        wav = normalize_audio(wav)
        # Small clean fade in/out (15ms) to avoid clicks
        fade = int(SR * 0.015)
        if len(wav) > 2 * fade:
            wav[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
            wav[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        sf.write(out_path, wav, SR)
        dur = len(wav) / float(SR)
        durations[key] = round(dur, 4)
        return dur

    d_intro = synth_item("intro", INTRO_TTS, speed=0.95, seed=42)
    print(f"[INTRO] {d_intro:.2f}s", flush=True)

    for q in MCQS:
        qid = q["id"]
        dq = synth_item(f"q{qid:02d}", build_question_tts(q), speed=0.95, seed=42 + qid)
        da = synth_item(f"a{qid:02d}", build_answer_tts(q), speed=0.95, seed=142 + qid)
        if qid % 5 == 0 or qid == 1:
            print(f"[Q{qid:02d}/50] q={dq:.2f}s a={da:.2f}s (elapsed {time.time()-t_start:.1f}s)", flush=True)

    d_outro = synth_item("outro", OUTRO_TTS, speed=0.95, seed=242)
    print(f"[OUTRO] {d_outro:.2f}s", flush=True)

    with open(os.path.join(AUDIO_DIR, "durations.json"), "w", encoding="utf-8") as f:
        json.dump(durations, f, indent=2)

    total_speech = sum(durations.values())
    total_video_est = total_speech + 50 * 4.2 + 3.0 + 3.0  # pauses + 3s countdowns + intro/outro pads
    print(f"DONE! Total speech={total_speech/60:.2f} min, Est video={total_video_est/60:.2f} min, Wall time={time.time()-t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
