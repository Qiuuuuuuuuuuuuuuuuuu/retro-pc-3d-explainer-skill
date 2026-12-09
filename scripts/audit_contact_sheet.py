"""
Extract a 12-frame 4x3 visual audit contact sheet and print ffprobe technical specs
from the final rendered MP4 before delivery.
"""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="Final MP4 path")
    ap.add_argument("--out", required=True, help="Output audit directory")
    args = ap.parse_args()

    vid = Path(args.video).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    probe = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-of", "json", str(vid),
    ], text=True)
    meta = json.loads(probe)
    dur = float(meta["format"]["duration"])
    print(f"FFPROBE: dur={dur:.2f}s size={int(meta['format']['size'])/(1024*1024):.2f}MB")
    for s in meta["streams"]:
        print(" ", s)

    stamps = [round((i + 0.5) * dur / 12.0, 2) for i in range(12)]
    inputs = []
    for i, ts in enumerate(stamps):
        f = out / f"f_{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(ts), "-i", str(vid), "-frames:v", "1", "-q:v", "3", str(f)], check=True)
        inputs += ["-i", str(f)]

    fc = (
        "".join(f"[{i}:v]scale=360:480[v{i}];" for i in range(12))
        + "[v0][v1][v2][v3]hstack=inputs=4[r0];[v4][v5][v6][v7]hstack=inputs=4[r1];[v8][v9][v10][v11]hstack=inputs=4[r2];[r0][r1][r2]vstack=inputs=3"
    )
    sheet = out / "final_audit_sheet.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-frames:v", "1", str(sheet)], check=True)
    print(f"AUDIT_SHEET_OK -> {sheet}")


if __name__ == "__main__":
    main()
