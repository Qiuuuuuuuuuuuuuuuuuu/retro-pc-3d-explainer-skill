"""
Composite Full-Screen Blender Cycles 3D Host anchor shots + Retro PC RGBA UI overlay.
Keeps 2D software tutorial demonstration screens 100% clean without corner character PIP clutter.
"""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

FPS = 30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
    args = ap.parse_args()

    root = Path(args.project).resolve()
    eng = root / "04_正式工程"
    renders = root / "03_视觉设计" / "blender" / "renders"
    tc = json.loads((root / "02_配音" / "timecodes.json").read_text(encoding="utf-8"))
    sents = tc["sentences"]
    total_dur = float(tc["duration"]) + 0.12
    ui_overlay = eng / "ui_overlay.mov"
    out_silent = eng / "video_silent.mp4"

    # Full-screen 3D Cycles anchor shots (customize indices to match your storyboard!)
    full_3d = [
        (renders / "shot_D01_s01_desk.mp4",    0.000,                        sents[0]["next_start"] + 0.15),
        (renders / "shot_D01_s03_s04.mp4",     max(0.0, sents[2]["start"] - 0.10),  sents[3]["next_start"] + 0.10),
        (renders / "shot_D03_s10_closeup.mp4", max(0.0, sents[9]["start"] - 0.10),  sents[9]["next_start"] + 0.10),
        (renders / "shot_D05_s20_s21.mp4",     max(0.0, sents[19]["start"] - 0.10), sents[20]["next_start"] + 0.10),
        (renders / "shot_D05_s24_nocross.mp4", max(0.0, sents[23]["start"] - 0.10), sents[23]["next_start"] + 0.10),
        (renders / "shot_D06_s31_s32.mp4",     max(0.0, sents[30]["start"] - 0.10), float(tc["duration"])),
    ]
    full_3d = [item for item in full_3d if item[0].exists()]
    assert ui_overlay.exists(), f"Missing UI overlay: {ui_overlay}"

    t0 = time.time()
    cmd = ["ffmpeg", "-y", "-loglevel", "warning"]
    cmd += ["-f", "lavfi", "-i", f"color=c=#19264A:s=1080x1440:r={FPS}:d={total_dur:.3f}"]
    for p, *_ in full_3d:
        cmd += ["-i", str(p)]
    ui_idx = 1 + len(full_3d)
    cmd += ["-i", str(ui_overlay)]

    filters = []
    cur = "0:v"
    for i, (_, s, e) in enumerate(full_3d):
        in_i = 1 + i
        tag, out = f"bg3d_{i}", f"st3d_{i}"
        filters.append(f"[{in_i}:v]tpad=stop_mode=clone:stop_duration=1.0,setpts=PTS-STARTPTS+{s:.3f}/TB[{tag}]")
        filters.append(f"[{cur}][{tag}]overlay=0:0:enable='between(t,{s:.3f},{e + 0.6:.3f})':eof_action=pass[{out}]")
        cur = out
    filters.append(f"[{cur}][{ui_idx}:v]overlay=0:0:shortest=1,format=yuv420p[vout]")

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-c:v", "libx264", "-crf", "16", "-preset", "fast",
        "-r", str(FPS), "-t", f"{total_dur:.3f}",
        "-movflags", "+faststart",
        str(out_silent),
    ]
    print(f"Compositing {len(full_3d)} full-3D shots + clean Retro PC RGBA UI...", flush=True)
    subprocess.run(cmd, check=True)
    print(f"COMPOSE_DONE -> {out_silent} ({out_silent.stat().st_size/(1024*1024):.2f} MB) in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
