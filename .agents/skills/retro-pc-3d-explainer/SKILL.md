---
name: retro-pc-3d-explainer
description: >-
  End-to-end 3:4 portrait (1080x1440, 30fps) tech explainer video production pipeline combining
  Retro PC OS desktop UI + real 2x Retina Playwright web/software captures + Blender 4.4 Cycles GPU
  3D block-style host studio (clip-free rig, 48-beat acting, 44.1kHz FFT spectral viseme lip-sync)
  + local IndexTTS voice cloning + natural breath tightening + sidechain-ducked BGM/SFX mixing
  + automated stillness/hard-cut QA and 12-frame visual contact-sheet audit.
---

# Retro PC + 3D Host Explainer Video Production Skill

> This file mirrors the repository root `SKILL.md` for `.agents/skills/` auto-discovery (Antigravity, Codex, Claude Code, Cursor, Windsurf). All referenced scripts and documents live at the repository root (`../../../scripts/`, `../../../references/`, `../../../templates/`).

## Step 0 — Bootstrap All Built-in & External Dependencies
Run the cross-platform dependency installer before starting production:
- **Windows**: `powershell -ExecutionPolicy Bypass -File ../../../scripts/install_all_deps.ps1 -InstallMissing`
- **macOS / Linux**: `bash ../../../scripts/install_all_deps.sh`
- Full download URLs & MCP instructions: [04_dependencies_and_mcp_setup.md](../../../references/04_dependencies_and_mcp_setup.md)

## Core 8-Stage Pipeline
1. **Script & Storyboard (`01_文稿与分镜/`)**: Split ~700–800 chars into 5–6 chapters (`D01`–`D06`), tagging every sentence `FULL_3D` (hook/turn/warning/outro) or `DEMO_2D` (pure Retro PC real software demo with **ZERO corner character PIP**).
2. **Narration & Timebase (`02_配音/`)**: Run `../../../scripts/synth_indextts.py` (using IndexTTS Python) or import recorded WAV to produce `narration_v1.wav`, `timecodes.json`, and `envelope.json`. See [03_audio_tts_and_bgm_guide.md](../../../references/03_audio_tts_and_bgm_guide.md).
3. **Real 2× Retina Web Captures (`03_视觉设计/real_captures/`)**: Run `../../../scripts/capture_web_assets.py` (Playwright dark-mode `device_scale_factor=2`) to capture real target websites, GitHub repos, LICENSE, SKILL.md, dropdowns, and trending pages. Never fake them with PPT bullet cards.
4. **Clip-Free Blender 4.4 Cycles 3D Studio (`03_视觉设计/blender/`)**: Run `../../../scripts/gen_screen_textures.py`, `../../../scripts/build_mc_host.py`, visually verify front + 3/4 zero-clipping stills, then run `../../../scripts/render_host_clips.py -- --project <dir> --mode resume_3d` (44.1kHz FFT viseme lip-sync + 48-beat acting). See [02_blender_3d_host_spec.md](../../../references/02_blender_3d_host_spec.md).
5. **Retro PC OS Real-Demo 2D Scene (`04_正式工程/scene.html`)**: Inherit `../../../templates/scene_retro_pc_template.html` and [01_retro_pc_design_system.md](../../../references/01_retro_pc_design_system.md). Verify 12 keyframes (`render_ui_overlay.py --keyframes`) before full 4-worker RGBA render (`ui_overlay.mov`).
6. **Composite & Natural Breath Tightening**: Run `../../../scripts/compose_final.py` (3D anchors + clean 2D demos, zero corner PIPs) then `../../../scripts/tighten_audio_video.py` (trims `>0.24s` gaps to `0.135s`, `0.28s` at chapters, protects `±0.35s` around transitions, single-pass integer-frame zero drift).
7. **Broadcast Mastering**: Run `../../../scripts/mix_audio.py` (2-act sidechain-ducked Lo-Fi BGM + remapped UI SFX + `loudnorm=I=-16:TP=-1.5:LRA=11`).
8. **Mandatory QA & Visual Audit**: Pass `node ../../../scripts/stillness.mjs --video <mp4> --out <qa_dir> --benchmark ep08-d07-v04` (near-still `<=25%`, `>2s` unchanged `<=20%`, hard cuts `=0`) AND inspect the 12-frame sheet from `../../../scripts/audit_contact_sheet.py` before delivering.
