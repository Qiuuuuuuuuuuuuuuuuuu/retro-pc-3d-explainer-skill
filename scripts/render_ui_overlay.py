"""
Deterministic 4-worker Playwright RGBA renderer for Retro PC scene.html.
Calls window.seekTo(t_sec) frame-by-frame and pipes lossless RGBA PNGs into qtrle MOV.
Supports --keyframes for a 6-second 12-frame visual verification contact sheet.
"""
import argparse
import json
import math
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

FPS = 30


def render_chunk(args):
    worker_id, start_f, end_f, scene_uri, tc_path, tmp_dir, chrome_path = args
    from playwright.sync_api import sync_playwright

    chunk_path = Path(tmp_dir) / f"ui_{worker_id:02d}.mov"
    tc = json.loads(Path(tc_path).read_text(encoding="utf-8"))

    ff_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "pipe:0",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        str(chunk_path),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_path, headless=True) if chrome_path else p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
        page.goto(scene_uri, wait_until="load")
        page.evaluate("tc => { window.TIMECODES = tc; }", tc)
        total = end_f - start_f
        for idx, f in enumerate(range(start_f, end_f)):
            t_sec = f / float(FPS)
            page.evaluate(f"window.seekTo({t_sec:.5f});")
            proc.stdin.write(page.screenshot(type="png", omit_background=True))
            if (idx + 1) % 300 == 0 or (idx + 1) == total:
                dt = time.time() - t0
                print(f"[UI Worker {worker_id}] {idx+1}/{total} ({(idx+1)/max(dt,0.01):.1f} fps)", flush=True)
        browser.close()
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"UI Worker {worker_id} ffmpeg failed")
    return worker_id, str(chunk_path), time.time() - t0


def render_keyframes(proj: Path, chrome_path: str):
    from playwright.sync_api import sync_playwright
    eng = proj / "04_正式工程"
    kf_dir = eng / "_ui_keyframes"
    kf_dir.mkdir(parents=True, exist_ok=True)
    tc = json.loads((proj / "02_配音" / "timecodes.json").read_text(encoding="utf-8"))
    dur = float(tc["duration"])
    stamps = [(f"kf_{i:02d}", round((i + 0.5) * dur / 12.0, 2)) for i in range(12)]
    for old_png in kf_dir.glob("*.png"):
        old_png.unlink()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_path, headless=True) if chrome_path else p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
        page.goto((eng / "scene.html").as_uri(), wait_until="load")
        page.evaluate("tc => { window.TIMECODES = tc; }", tc)
        for name, ts in stamps:
            page.evaluate(f"window.seekTo({ts:.4f});")
            page.screenshot(path=str(kf_dir / f"{name}.png"), type="png")
        browser.close()
    files = sorted(kf_dir.glob("*.png"))[:12]
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f in files:
        cmd += ["-i", str(f)]
    cmd += [
        "-filter_complex",
        "".join(f"[{i}:v]scale=360:480[v{i}];" for i in range(12))
        + "[v0][v1][v2][v3]hstack=inputs=4[r0];[v4][v5][v6][v7]hstack=inputs=4[r1];[v8][v9][v10][v11]hstack=inputs=4[r2];[r0][r1][r2]vstack=inputs=3",
        "-frames:v", "1", str(kf_dir / "ui_keyframes_sheet.jpg"),
    ]
    subprocess.run(cmd, check=True)
    print(f"KEYFRAMES_OK -> {kf_dir / 'ui_keyframes_sheet.jpg'}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--keyframes", action="store_true")
    ap.add_argument("--chrome", default="")
    args = ap.parse_args()

    proj = Path(args.project).resolve()
    eng = proj / "04_正式工程"
    tc_path = proj / "02_配音" / "timecodes.json"
    if args.keyframes:
        render_keyframes(proj, args.chrome)
        return

    tc = json.loads(tc_path.read_text(encoding="utf-8"))
    total_frames = int(math.ceil((float(tc["duration"]) + 0.12) * FPS))
    tmp_dir = eng / "_ui_chunks"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_overlay = eng / "ui_overlay.mov"

    t_all = time.time()
    chunk_size = (total_frames + args.workers - 1) // args.workers
    tasks = []
    for w in range(args.workers):
        s = w * chunk_size
        e = min(total_frames, s + chunk_size)
        if s < e:
            tasks.append((w, s, e, (eng / "scene.html").as_uri(), str(tc_path), str(tmp_dir), args.chrome))

    results = {}
    with ProcessPoolExecutor(max_workers=len(tasks)) as ex:
        futs = [ex.submit(render_chunk, t) for t in tasks]
        for fut in as_completed(futs):
            wid, cpath, dt = fut.result()
            results[wid] = cpath
            print(f"[Done] UI Worker {wid} in {dt:.1f}s", flush=True)

    concat_txt = tmp_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{Path(results[i]).as_posix()}'" for i in sorted(results)), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(out_overlay)], check=True)
    print(f"UI_OVERLAY_DONE -> {out_overlay} in {time.time() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
