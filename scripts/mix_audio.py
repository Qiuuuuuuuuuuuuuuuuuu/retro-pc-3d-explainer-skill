"""
Sidechain-ducked 2-Act Lo-Fi BGM + remapped UI SFX + EBU R128 loudnorm (-16 LUFS) audio masterer.
Place Freesound CC0/CC-BY MP3s in --sfx-dir (bgm_act1.mp3, bgm_act2.mp3, pop.mp3, bubble.mp3, click.mp3, swoosh.mp3, toast.mp3, pwr.mp3, bell.mp3).
"""
import argparse
import json
import os
import subprocess
from pathlib import Path
import numpy as np

SR = 44100


def remap_time(old_t: float, segs: list) -> float:
    for s in segs:
        if old_t <= s["old_start"]:
            return s["new_start"]
        if s["old_start"] <= old_t <= s["old_end"]:
            return s["new_start"] + (old_t - s["old_start"])
    return segs[-1]["new_end"]


def load_audio_stereo(path: Path) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "f32le", "pipe:1",
    ])
    return np.frombuffer(raw, dtype=np.float32).reshape((-1, 2)).copy()


def find_audio(sfx_dir: Path, names: list) -> Path | None:
    for n in names:
        p = sfx_dir / n
        if p.exists():
            return p
    return None


def loop_fill(arr: np.ndarray, target_len: int, fade_sec: float = 1.2) -> np.ndarray:
    out = np.zeros((target_len, 2), dtype=np.float32)
    n = len(arr)
    fade = min(int(fade_sec * SR), n // 4)
    pos = 0
    while pos < target_len:
        take = min(n, target_len - pos)
        seg = arr[:take].copy()
        if pos > 0 and fade > 0:
            fl = min(fade, take)
            seg[:fl] *= np.linspace(0.0, 1.0, fl, dtype=np.float32)[:, None]
        if pos + take < target_len and fade > 0:
            fl = min(fade, take)
            seg[-fl:] *= np.linspace(1.0, 0.0, fl, dtype=np.float32)[:, None]
        out[pos:pos + take] += seg
        pos += max(1, take - fade)
    return out


def add_sfx(buf: np.ndarray, sfx: np.ndarray | None, t_sec: float, gain: float = 0.20, max_sec: float = 1.6):
    if sfx is None:
        return
    start = int(round(t_sec * SR))
    if start < 0 or start >= len(buf):
        return
    clip = sfx[:int(round(max_sec * SR))].copy()
    fo = min(int(0.08 * SR), len(clip) // 4)
    if fo > 0:
        clip[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    end = min(len(buf), start + len(clip))
    buf[start:end] += clip[:end - start] * gain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
    ap.add_argument("--sfx-dir", default="", help="Directory containing BGM & SFX MP3 files")
    ap.add_argument("--out", default="", help="Output mastered MP4 path")
    args = ap.parse_args()

    root = Path(args.project).resolve()
    eng = root / "04_正式工程"
    sfx_dir = Path(args.sfx_dir).resolve() if args.sfx_dir else (eng / "audio" / "sfx")
    out_dir = root / "05_成品交付"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = Path(args.out).resolve() if args.out else (out_dir / "final_mastered.mp4")

    tmap = json.loads((eng / "time_map.json").read_text(encoding="utf-8"))
    segs = tmap["segments"]
    total_sec = float(tmap["new_duration"])
    total_samples = int(round(total_sec * SR))

    voice_raw = load_audio_stereo(eng / "voice_tight.wav")
    voice = np.zeros((total_samples, 2), dtype=np.float32)
    voice[:min(len(voice_raw), total_samples)] = voice_raw[:min(len(voice_raw), total_samples)]

    # Sidechain voice ducking envelope (180ms moving average)
    mono_abs = np.mean(np.abs(voice), axis=1)
    win = int(0.18 * SR)
    env = np.convolve(mono_abs, np.ones(win, dtype=np.float32) / float(win), mode="same")
    duck = np.clip((env - 0.010) / 0.045, 0.0, 1.0)
    bgm_gain = (0.26 - 0.125 * duck)[:, None]

    # Optional 2-Act Lo-Fi BGM crossfade
    bgm = np.zeros((total_samples, 2), dtype=np.float32)
    b1_p = find_audio(sfx_dir, ["bgm_act1.mp3", "fs_728685_Upbeat-downtempo-cool-lofi-ish.mp3"])
    b2_p = find_audio(sfx_dir, ["bgm_act2.mp3", "fs_696111_Upbeat-Background-Music.mp3"]) or b1_p
    if b1_p:
        split_s = int(round(total_samples * 0.54))
        xf = int(round(2.0 * SR))
        bgm1 = loop_fill(load_audio_stereo(b1_p), split_s + xf, fade_sec=1.5)
        bgm2 = loop_fill(load_audio_stereo(b2_p), total_samples - split_s + xf, fade_sec=1.5)
        bgm[:split_s] = bgm1[:split_s]
        xf_s = split_s - xf // 2
        xf_e = xf_s + xf
        t_xf = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        bgm[xf_s:xf_e] = bgm1[xf_s:xf_e] * (1.0 - t_xf) + bgm2[:xf] * t_xf
        bgm[xf_e:] = bgm2[xf:xf + (total_samples - xf_e)]
        fi, fo = int(0.8 * SR), int(2.4 * SR)
        bgm[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        bgm[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
        bgm = bgm * bgm_gain * 0.58

    # Optional UI SFX cues
    sfx_map = {
        "pop":    find_audio(sfx_dir, ["pop.mp3", "fs_328119_Pop-9.mp3"]),
        "bubble": find_audio(sfx_dir, ["bubble.mp3", "fs_411462_Bubble-Pop.mp3"]),
        "click":  find_audio(sfx_dir, ["click.mp3", "fs_678248_Mouse-Click-Sound-mp3.mp3"]),
        "swoosh": find_audio(sfx_dir, ["swoosh.mp3", "fs_786514_swoosh_v2.mp3"]),
        "toast":  find_audio(sfx_dir, ["toast.mp3", "fs_878254_UI-Toast-Notification.mp3"]),
        "pwr":    find_audio(sfx_dir, ["pwr.mp3", "fs_328120_PowerUp-wav.mp3"]),
        "bell":   find_audio(sfx_dir, ["bell.mp3", "fs_571513_Soft-Notifications-Bell-Ding-Dong-mp3.mp3"]),
    }
    sfx_lib = {k: (load_audio_stereo(v) if v else None) for k, v in sfx_map.items()}
    sfx_track = np.zeros((total_samples, 2), dtype=np.float32)

    cues_file = eng / "sfx_cues.json"
    if cues_file.exists():
        for tc_s, key, g in json.loads(cues_file.read_text(encoding="utf-8")):
            add_sfx(sfx_track, sfx_lib.get(key), remap_time(float(tc_s), segs), gain=float(g))

    mix = voice + bgm + sfx_track
    peak = float(np.max(np.abs(mix)))
    if peak > 0.96:
        mix *= (0.96 / peak)

    raw_wav = eng / "master_mix_raw.wav"
    p = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
        "-c:a", "pcm_s16le", str(raw_wav),
    ], stdin=subprocess.PIPE)
    p.stdin.write(mix.astype(np.float32).tobytes())
    p.stdin.close()
    assert p.wait() == 0

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(eng / "video_tight.mp4"),
        "-i", str(raw_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True)
    print(f"FINAL_MP4_OK -> {out_mp4} ({out_mp4.stat().st_size/(1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
