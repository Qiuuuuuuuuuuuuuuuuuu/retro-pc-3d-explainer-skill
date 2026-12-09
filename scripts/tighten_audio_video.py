"""
Synced Auto-Editor Silence/Breath Trimmer (音画同步智能剪气口):
Detects all silent breath gaps (> 0.18s) in 口播配音_v1.wav, compresses them down to
a crisp natural 0.065s breath (or 0.16s at chapter boundaries), trims BOTH voice WAV
and composited video_silent.mp4 on the exact same frame-accurate keep-segments, and
exports time_map.json so mix_audio.py remaps every SFX cue and lays unbroken BGM!
"""
import json
import subprocess
import wave
from pathlib import Path
import numpy as np

import argparse, os
_ap = argparse.ArgumentParser()
_ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
_args = _ap.parse_args()
ROOT = Path(_args.project).resolve()
ENG = ROOT / "04_正式工程"
VOICE_IN = ROOT / "02_配音" / ("narration_v1.wav" if (ROOT / "02_配音" / "narration_v1.wav").exists() else "口播配音_v1.wav")
TC = json.loads((ROOT / "02_配音" / "timecodes.json").read_text(encoding="utf-8"))
VIDEO_IN = ENG / "video_silent.mp4"

VOICE_OUT = ENG / "voice_tight.wav"
VIDEO_OUT = ENG / "video_tight.mp4"
MAP_OUT = ENG / "time_map.json"

FPS = 30
SILENCE_THRESH = 0.0085
MIN_GAP_TO_CUT = 0.24
KEEP_BREATH_S = 0.135
KEEP_CHAPTER_S = 0.280


def build_keep_segments():
    wf = wave.open(str(VOICE_IN), "rb")
    sr = wf.getframerate()
    ch = wf.getnchannels()
    raw = wf.readframes(wf.getnframes())
    wf.close()
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, ch) / 32768.0
    total_s = len(audio) / float(sr)

    mono = np.abs(audio).mean(axis=1)
    win = int(0.020 * sr)
    env = np.convolve(mono, np.ones(win, dtype=np.float32) / float(win), mode="same")
    silent = env < SILENCE_THRESH
    changes = np.diff(silent.astype(np.int8), prepend=0, append=0)
    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]

    chapter_cuts = [v["end"] for k, v in TC["chapters"].items() if k != "D06"]
    # Protect every scene transition dissolve window so breath-trimming never slices through a transition!
    trans_points = [4.271, 9.686, 17.204, 42.955, 48.530, 59.161, 91.182, 104.226, 113.517, 120.653, 130.608, 138.485, 147.250, 157.752]

    # Build list of cut intervals (snap to 1/30s frame grid so audio & video never drift!)
    cut_intervals = []
    for s_idx, e_idx in zip(starts, ends):
        gs = s_idx / float(sr)
        ge = e_idx / float(sr)
        gdur = ge - gs
        if gdur <= MIN_GAP_TO_CUT:
            continue
        # Don't slice through a scene-transition dissolve window (keep smooth transition intact!)
        if any(abs(tp - gs) < 0.35 or abs(tp - ge) < 0.35 or (gs <= tp <= ge) for tp in trans_points):
            continue
        # Don't cut the very start lead-in (keep tiny 0.06s) or very end tail (keep 0.35s)
        if gs < 0.02:
            keep = 0.06
            cs = gs + keep
            ce = ge
        elif ge > total_s - 0.15:
            keep = 0.35
            cs = gs + keep
            ce = ge
        else:
            is_ch_break = any(abs(cc - ge) < 0.35 or abs(cc - gs) < 0.35 for cc in chapter_cuts)
            keep = KEEP_CHAPTER_S if is_ch_break else KEEP_BREATH_S
            # Keep half breath before cut, half after cut so consonants/tails stay 100% crisp!
            cs = gs + keep * 0.55
            ce = ge - keep * 0.45
        # Snap cut bounds to exact 30fps frame boundaries
        f_cs = int(round(cs * FPS))
        f_ce = int(round(ce * FPS))
        if f_ce - f_cs >= 2:  # at least 2 frames trimmed
            cut_intervals.append((f_cs / FPS, f_ce / FPS))

    # Invert cut intervals into keep segments
    keeps = []
    cur = 0.0
    for cs, ce in cut_intervals:
        if cs > cur:
            keeps.append((round(cur, 4), round(cs, 4)))
        cur = max(cur, ce)
    if cur < total_s:
        keeps.append((round(cur, 4), round(total_s, 4)))

    # Assemble tightened voice WAV with 12ms smooth crossfades at every splice!
    xf = int(0.012 * sr)
    pieces = []
    new_cursor = 0.0
    time_map = []
    for idx, (ks, ke) in enumerate(keeps):
        a = int(round(ks * sr))
        b = min(len(audio), int(round(ke * sr)))
        seg = audio[a:b].copy()
        if idx > 0 and len(seg) > xf * 2:
            seg[:xf] *= np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        if idx < len(keeps) - 1 and len(seg) > xf * 2:
            seg[-xf:] *= np.linspace(1.0, 0.0, xf, dtype=np.float32)[:, None]
        pieces.append(seg)
        dur = (b - a) / float(sr)
        time_map.append({
            "old_start": ks,
            "old_end": ke,
            "new_start": round(new_cursor, 4),
            "new_end": round(new_cursor + dur, 4),
        })
        new_cursor += dur

    tight_audio = np.concatenate(pieces, axis=0)
    tight_i16 = np.clip(tight_audio * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(VOICE_OUT), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(tight_i16.tobytes())

    MAP_OUT.write_text(json.dumps({
        "old_duration": round(total_s, 3),
        "new_duration": round(new_cursor, 3),
        "trimmed_seconds": round(total_s - new_cursor, 3),
        "segments": time_map,
    }, indent=2), encoding="utf-8")

    print(f"AUDIO TIGHTENED: {total_s:.2f}s -> {new_cursor:.2f}s (trimmed {total_s - new_cursor:.2f}s across {len(cut_intervals)} breath gaps)", flush=True)
    return time_map, new_cursor


def trim_video(time_map):
    assert VIDEO_IN.exists(), f"Missing {VIDEO_IN}"
    # Use exact integer frame-number select expression (single-pass, zero RAM overhead, zero drift!)
    terms = []
    for seg in time_map:
        f0 = int(round(seg["old_start"] * FPS))
        f1 = max(f0, int(round(seg["old_end"] * FPS)) - 1)
        terms.append(f"between(n,{f0},{f1})")
    sel_expr = "+".join(terms)
    vf = f"select='{sel_expr}',setpts=N/FRAME_RATE/TB"

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-i", str(VIDEO_IN),
        "-vf", vf,
        "-c:v", "libx264", "-crf", "16", "-preset", "fast",
        "-r", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(VIDEO_OUT),
    ], check=True)
    print(f"VIDEO TIGHTENED -> {VIDEO_OUT} ({VIDEO_OUT.stat().st_size/(1024*1024):.2f} MB)", flush=True)


def main():
    tmap, _ = build_keep_segments()
    if VIDEO_IN.exists():
        trim_video(tmap)
    else:
        print("NOTE: video_silent.mp4 not yet built; audio & time_map.json ready!", flush=True)


if __name__ == "__main__":
    main()
