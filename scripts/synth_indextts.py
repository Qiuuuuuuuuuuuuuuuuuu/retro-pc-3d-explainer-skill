"""
Portable batch voiceover synthesizer for local IndexTTS (https://github.com/index-tts/index-tts).
Run with IndexTTS's dedicated Python interpreter:
  /path/to/index-tts/python scripts/synth_indextts.py \
    --tts-root /path/to/index-tts \
    --prompt-wav /path/to/reference_voice.wav \
    --script-json ./my-ep/01_文稿与分镜/lines.json \
    --project ./my-ep

lines.json format:
  [
    {"chapter": "D01", "action": "click_excited", "cam": "cam_front_desk",
     "display_text": "刷到一个特别好用的 AI 神器。", "tts_text": "刷到一个特别好用的 A I 神器。", "pause_s": 0.22}
  ]
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
import soundfile as sf


def trim_silence(x: np.ndarray, sr: int, thresh: float = 0.012, pad_s: float = 0.045) -> np.ndarray:
    if x.ndim > 1:
        x = x.mean(axis=1)
    idx = np.where(np.abs(x) > thresh)[0]
    if len(idx) == 0:
        return x
    pad = int(pad_s * sr)
    y = x[max(0, idx[0] - pad):min(len(x), idx[-1] + pad)].copy()
    fade = min(int(0.015 * sr), len(y) // 4)
    if fade > 1:
        y[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        y[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts-root", default=os.environ.get("INDEXTTS_ROOT", "./external/index-tts"))
    ap.add_argument("--prompt-wav", required=True, help="Reference voice WAV for zero-shot cloning")
    ap.add_argument("--script-json", required=True, help="JSON list of spoken lines")
    ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
    args = ap.parse_args()

    tts_root = Path(args.tts_root).resolve()
    proj = Path(args.project).resolve()
    out_dir = proj / "02_配音"
    sent_dir = out_dir / "sentences"
    sent_dir.mkdir(parents=True, exist_ok=True)
    lines = json.loads(Path(args.script_json).read_text(encoding="utf-8"))

    os.chdir(str(tts_root))
    sys.path.insert(0, str(tts_root))
    from indextts.infer import IndexTTS

    t0 = time.time()
    tts = IndexTTS(cfg_path="checkpoints/config.yaml", model_dir="checkpoints", is_fp16=True)

    sr = 24000
    lead = np.zeros(int(0.18 * sr), dtype=np.float32)
    pieces = [lead]
    cursor = len(lead)
    sentence_records = []
    chapter_spans = {}

    for i, item in enumerate(lines, 1):
        ch = item["chapter"]
        out_wav = sent_dir / f"s{i:02d}_{ch}.wav"
        if not (out_wav.exists() and out_wav.stat().st_size > 10000):
            print(f"[{i:02d}/{len(lines)}] {ch}: {item['tts_text']}", flush=True)
            tts.infer(audio_prompt=str(Path(args.prompt_wav).resolve()), text=item["tts_text"], output_path=str(out_wav))
        data, file_sr = sf.read(str(out_wav), dtype="float32")
        sr = file_sr
        trimmed = trim_silence(data, sr)
        rms = float(np.sqrt(np.mean(trimmed ** 2))) + 1e-8
        trimmed = np.clip(trimmed * (0.145 / rms), -0.96, 0.96)

        start_t = cursor / sr
        pieces.append(trimmed)
        cursor += len(trimmed)
        end_t = cursor / sr

        pause = np.zeros(int(float(item.get("pause_s", 0.22)) * sr), dtype=np.float32)
        pieces.append(pause)
        cursor += len(pause)

        sentence_records.append({
            "index": i, "chapter": ch,
            "action": item.get("action", "talk_idle"),
            "cam": item.get("cam", "cam_front_desk"),
            "text": item["display_text"],
            "start": round(start_t, 3), "end": round(end_t, 3), "next_start": round(cursor / sr, 3),
        })
        if ch not in chapter_spans:
            chapter_spans[ch] = {"start": round(start_t, 3), "end": round(cursor / sr, 3)}
        else:
            chapter_spans[ch]["end"] = round(cursor / sr, 3)

    full = np.concatenate(pieces)
    peak = float(np.max(np.abs(full)))
    if peak > 0.94:
        full *= (0.94 / peak)

    raw_tmp = out_dir / "_tmp_raw.wav"
    sf.write(str(raw_tmp), full, sr, subtype="PCM_16")
    final_wav = out_dir / "narration_v1.wav"
    final_mp3 = out_dir / "narration_v1.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_tmp), "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(final_wav)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(final_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(final_mp3)], check=True)
    raw_tmp.unlink(missing_ok=True)

    total_dur = len(full) / sr
    fps = 30
    n_frames = int(np.ceil(total_dur * fps))
    step = sr / fps
    env = [round(min(1.0, float(np.sqrt(np.mean(full[int(f*step):min(len(full), int((f+1)*step))] ** 2))) / 0.25), 4)
           if min(len(full), int((f+1)*step)) > int(f*step) else 0.0 for f in range(n_frames)]

    (out_dir / "timecodes.json").write_text(json.dumps({
        "duration": round(total_dur, 3), "sample_rate": 44100,
        "chapters": chapter_spans, "sentences": sentence_records,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "envelope.json").write_text(json.dumps({"fps": fps, "duration": round(total_dur, 3), "envelope": env}), encoding="utf-8")
    print(f"SYNTH_DONE: {total_dur:.2f}s ({len(lines)} lines) in {time.time()-t0:.1f}s -> {final_mp3}")


if __name__ == "__main__":
    main()
