---
name: retro-pc-3d-explainer
description: >-
  End-to-end 3:4 portrait (1080x1440, 30fps) tech explainer video production pipeline combining
  Retro PC OS desktop UI + real 2x Retina Playwright web/software captures + Blender 4.4 Cycles GPU
  3D block-style host studio (clip-free rig, 48-beat acting, 44.1kHz FFT spectral viseme lip-sync)
  + local IndexTTS voice cloning + natural breath tightening + sidechain-ducked BGM/SFX mixing
  + automated stillness/hard-cut QA and 12-frame visual contact-sheet audit.
  Use when asked to create, replicate, or automate a Retro PC + 3D host explainer video from script
  to final mastered MP4, or to bootstrap all required dependencies (Blender, Blender MCP, IndexTTS,
  Playwright, FFmpeg, Node.js).
---

# Retro PC + 3D Host Explainer Video Production Skill

Turn a topic or script into a polished, non-PPT **3:4 vertical (`1080×1440`, `30fps`)** tech explainer video that alternates cleanly between:
1. **Full-Screen Blender Cycles GPU 3D Studio Host Anchors** (opening hook, chapter turns, high-emotion warnings, outro) — Mojang Official Trailer / Bare Bones block character with warm-key + cyan-rim cinematic lighting, real glowing dual-monitor screens, clip-free desk/arm/neck rig, dense physical acting choreography, and 44.1kHz FFT spectral viseme lip-sync;
2. **Distraction-Free Retro PC OS Real-Software Demos** (no corner character clutter on tutorial screens!) — Classic OS menubar + Win95 taskbar + deep teal-navy blueprint grid hosting **real 2× Retina Playwright web captures** (GitHub repos, LICENSE, code files, docs), live-streaming simulated IDE/CLI terminals, Win95 critical alerts, and real Before/After interactive web preview sliders.

---

## Quick Start for Any AI Agent

### Step 0 — Bootstrap & Verify All Built-in and External Dependencies
Before creating assets or rendering, verify the host machine has every required runtime and external tool installed. See [references/04_dependencies_and_mcp_setup.md](references/04_dependencies_and_mcp_setup.md) for full download URLs and manual instructions.

- **Windows (PowerShell)**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1 -InstallMissing
  ```
  *(Add `-ConfigureCodex` or `-ConfigureAntigravity` to auto-register `mcp-for-blender`; add `-CloneIndexTTS` to clone IndexTTS locally.)*
- **macOS / Linux**:
  ```bash
  bash scripts/install_all_deps.sh
  ```

Required toolchain summary:
| Layer | Tool | Purpose |
| :--- | :--- | :--- |
| Core | Python 3.10+, Node.js 18+, FFmpeg, Git | Orchestration, QA, video/audio encoding |
| 2D UI & Web Capture | `playwright` + Chromium, `numpy`, `pillow`, `scipy`, `soundfile` | 2× Retina real web captures & deterministic RGBA frame rendering |
| 3D Host & Studio | Blender 4.4+ (Cycles GPU OptiX/CUDA/Metal) + `uv`/`uvx` + `ahujasid/mcp-for-blender` | 3D block host modeling, lighting, FFT lip-sync & batch rendering |
| Voiceover TTS | IndexTTS (`index-tts/index-tts`) or user-provided WAV/MP3 | Zero-shot cloned Chinese/English narration + exact sentence timecodes |
| Music & SFX | Freesound CC0/CC-BY BGM + UI SFX | 2-act sidechain-ducked Lo-Fi BGM + interaction SFX |

---

## Standard 8-Stage Production Pipeline

Always execute these stages in order and verify visual/audio outputs at every gate before spending GPU time on full-video renders.

### Stage 1 — Script & Storyboard Lock (`01_文稿与分镜/`)
1. Write a tight spoken script (~700–800 Chinese characters ≈ 2.5–3 min).
2. Break into 5–6 chapters (`D01`–`D06`) and explicitly label every sentence as either:
   - **`FULL_3D`** (hook, promise, chapter turn, warning highlight, outro — full-screen 3D Cycles host + compact floating Retro PC HUD widget at top), OR
   - **`DEMO_2D`** (pure Retro PC OS real software demonstration — **ZERO corner character PIP** so complex UI stays clean and readable).
3. Get user approval on script & shot list before synthesizing final audio.

### Stage 2 — Narration Synthesis & Exact Timebase (`02_配音/`)
1. Synthesize sentence-by-sentence via `scripts/synth_indextts.py` (using IndexTTS's dedicated Python environment) or import user's recorded WAV.
   - Use pronunciation-friendly `tts_text` (e.g., `"A I"`, `"M I T"`, `"Read Me"`) while keeping crisp `display_text` for subtitles.
2. Output single source of truth:
   - `02_配音/narration_v1.wav` (44.1kHz stereo) + `narration_v1.mp3`
   - `02_配音/timecodes.json` (millisecond sentence & chapter boundaries)
   - `02_配音/envelope.json` (30fps normalized RMS envelope)
3. See [references/03_audio_tts_and_bgm_guide.md](references/03_audio_tts_and_bgm_guide.md) for natural breath-trimming rules.

### Stage 3 — Capture Real 2× Retina Software Screenshots (`03_视觉设计/real_captures/`)
- **Hard Rule (Anti-PPT)**: Never fake GitHub pages, docs, or software UIs with plain white cards + bullet text!
- Run `scripts/capture_web_assets.py` (Playwright `device_scale_factor=2`, dark color scheme) to capture crisp real screenshots of target websites, repositories, `LICENSE`, `README`, dropdown menus, and trending pages.
- Visually inspect every captured PNG before embedding it into the 2D scene.

### Stage 4 — Build & Verify Clip-Free Blender 3D Studio (`03_视觉设计/blender/`)
Read [references/02_blender_3d_host_spec.md](references/02_blender_3d_host_spec.md) carefully before editing 3D geometry.
1. Generate emissive monitor screen textures via `scripts/gen_screen_textures.py` (or plug in real Playwright screenshots).
2. Build master `.blend` scene with `scripts/build_mc_host.py`:
   - `blender --background --python scripts/build_mc_host.py -- --project <project_dir>`
   - Enforces verified **zero-clipping clearances**: hands hover cleanly ~1cm above keyboard/mouse, slim `2.95U` arms sit snug outside torso seam (`+0.515*aw`), elevated head pivot (`th + 0.92U`) prevents chin-to-collar clipping, chair backrest offset behind torso.
3. Render & visually inspect front + 3/4 still previews (`mc_studio_preview.jpg`) before rendering video clips.
4. Render full-screen 3D anchor shots via `scripts/render_host_clips.py -- --project <project_dir> --mode resume_3d`:
   - Uses 44.1kHz 3-band Hann FFT spectral visemes (natural Chinese syllable open/close + vowel `o/a/ee` width/height variation) + 8-frame continuous blink + spring-damped physical acting beats (`CHOREO_BEATS`).
   - Supports checkpoint resume (`resume_3d` skips shots newer than `.blend`).

### Stage 5 — Build Retro PC OS 2D Real-Demo Scene (`04_正式工程/scene.html`)
Read [references/01_retro_pc_design_system.md](references/01_retro_pc_design_system.md) and start from `templates/scene_retro_pc_template.html`.
- Persistent brand chrome across EVERY frame (both 2D & 3D):
  - Top Menubar (`0–50px`): `AI OS` badge + chapter pills + live green LED status (`● WEB // GITHUB`, `● IDE // SKILL.MD`, `● CLI // INSTALL`)
  - Action Step Pill (`top: 58px`)
  - Bottom Subtitle Capsule (`bottom: 74px`, cyan glow border, yellow/mint keyword highlights)
  - Bottom Win95 Taskbar (`1380–1440px`, embossed start button + chapter tabs + live running digital clock)
- During `FULL_3D` windows, set `#bg-2d { opacity: 0 }` so the 3D Cycles host shines through cleanly behind the top/bottom Retro PC OS chrome + compact top floating widgets.
- During `DEMO_2D` windows, keep **continuous viewport-safe camera motion** (`scale <= 1.045`, smooth zoom/pan/scroll inside clipped browser/IDE panes, animated mouse cursor + click ripples, 14-frame `#trans-veil` dissolve bridges across every transition) so zero single-frame hard cuts and low stillness metrics are guaranteed.
- **Keyframe Gate**: Run `python scripts/render_ui_overlay.py --project <project_dir> --keyframes` (~6 seconds) and visually inspect the 12-frame contact sheet before rendering all frames!
- Full RGBA overlay render: `python scripts/render_ui_overlay.py --project <project_dir>` (4 Playwright workers → lossless `ui_overlay.mov`).

### Stage 6 — Layer Composite & Drift-Free Natural Breath Tightening (`04_正式工程/`)
1. Composite full-screen Cycles 3D shots + RGBA Retro PC UI overlay:
   ```bash
   python scripts/compose_final.py --project <project_dir>
   ```
   - Adds `tpad=stop_mode=clone:stop_duration=1.0` tail protection on every 3D shot so tails never flash black.
2. Trim overly long TTS pauses without sounding rushed or breaking dissolves:
   ```bash
   python scripts/tighten_audio_video.py --project <project_dir>
   ```
   - Trims silence gaps `> 0.24s` down to `0.135s` (`0.28s` at chapter breaks) while protecting `±0.35s` around all scene transition points.
   - Uses single-pass integer-frame `select='between(n,...)',setpts=N/FRAME_RATE/TB` for zero A/V drift.

### Stage 7 — Sidechain-Ducked BGM + UI SFX Mastering (`05_成品交付/`)
```bash
python scripts/mix_audio.py --project <project_dir> --sfx-dir <sfx_dir>
```
- 2-act Lo-Fi BGM crossfaded cleanly at the practical-demo chapter midpoint;
- Automatic voice sidechain ducking;
- Remapped UI SFX cues (`pop`, `click`, `swoosh`, `toast`, `pwr`, `bell`) aligned via `time_map.json`;
- Broadcast loudness normalization: `loudnorm=I=-16:TP=-1.5:LRA=11` → AAC 192kbps 44.1kHz Stereo + `+faststart`.

### Stage 8 — Mandatory Automated QA & 12-Frame Visual Audit (`06_审片与QA/`)
Never deliver an unverified MP4!
1. Run motion/stillness/hard-cut gate:
   ```bash
   node scripts/stillness.mjs --video <final.mp4> --out <qa_dir> --benchmark ep08-d07-v04
   ```
   - Target pass line: near-still `<= 25%`, `>2s` unchanged composition `<= 20%`, unregistered single-frame hard cuts `= 0`.
2. Run 12-frame contact sheet & `ffprobe` spec audit:
   ```bash
   python scripts/audit_contact_sheet.py --video <final.mp4> --out <audit_dir>
   ```
   - Visually inspect `final_audit_sheet.jpg` to verify zero subtitle overlap, zero window edge clipping, zero 3D rig clipping, and crisp readability.
3. Explicitly tell the user which checks passed and note that 1× subjective real-time watching/listening remains for user review.

---

## Hard Quality Guardrails (Lessons Learned)
- **No PPT Decks**: Reject white-background card grids with bullet text + fade-in. Every tutorial beat must show real software UI, real screenshots, live terminal streaming, or a real Before/After visual result.
- **No Corner Character Clutter on Dense 2D Demos**: Keep 3D host on full-screen anchor shots (`FULL_3D`) and let 2D software demos breathe cleanly.
- **No Discrete 3-Mouth Frame-Swapping or High-Frequency Arm Jitter**: Always use flush compact mouth + FFT spectral visemes + spring-damped choreography.
- **No Aggressive Breath Cutting**: Keep `~0.135s` natural breaths (`0.28s` between chapters) and protect `±0.35s` around transition veils.
