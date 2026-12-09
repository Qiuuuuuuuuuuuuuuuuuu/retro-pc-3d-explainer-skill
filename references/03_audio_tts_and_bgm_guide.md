# 03｜IndexTTS 配音克隆、自然气口剪辑与 BGM/SFX 混音规范

## 1. 本地 IndexTTS 分句配音与精确时间轴
- 推荐使用本地 **IndexTTS**（`https://github.com/index-tts/index-tts`）逐句合成，自动导出：
  - `02_配音/narration_v1.wav`（44.1kHz Stereo）与 `narration_v1.mp3`
  - `02_配音/timecodes.json`（每句精确起止秒数 + 章节起止）
  - `02_配音/envelope.json`（30fps 归一化音量包络）
- **中英混排发音技巧**：在脚本里区分 `display_text`（字幕显示原文，如 `AI`、`MIT`、`README`、`SKILL.md`）与 `tts_text`（供 TTS 朗读，如 `A I`、`M I T`、`Read Me`、`Skill 点 M D`），大幅提升吐字自然度。
- 若无本地 GPU 跑 IndexTTS，可直接用用户录制的干声 WAV/MP3 或 Edge-TTS，再用 Whisper/手标生成同等格式的 `timecodes.json`。

## 2. 自然气口剪辑（拒绝生硬急促与转场撕裂）
TTS 句间或句内偶尔会出现较长空白气口。`scripts/tighten_audio_video.py` 采用经用户实测通过的**自然气口参数**：
- `MIN_GAP_TO_CUT = 0.24s`：只裁剪大于 `0.24s` 的过长静音；
- `KEEP_BREATH_S = 0.135s`：普通句内/句间保留 `0.135s` 舒适呼吸气口（切忌压到 `0.06s` 以下，会像机关枪）；
- `KEEP_CHAPTER_S = 0.280s`：章节切换处保留 `0.28s` 喘息节奏；
- **转场保护区（极其重要）**：跳过所有 `trans_points ± 0.35s` 范围内的停顿，避免把 14 帧溶解转场切碎成一帧硬切！
- **零漂移单 pass 帧剪裁**：视频统一使用 FFmpeg 整数帧 `-vf "select='between(n,f0,f1)+...',setpts=N/FRAME_RATE/TB"`，彻底避免多段拼接累计漂移，并输出 `time_map.json` 供后续音效精准重映射。

## 3. 广播级混音（`scripts/mix_audio.py`）
- **双段 BGM 交叉淡入淡出**：前半概念段与后半实操避坑段各配一首轻快 Lo-Fi BGM（2 秒平滑交叉淡化），避免 3 分钟听觉疲劳。
- **人声侧链闪避（Sidechain Ducking）**：基于旁白 180ms 移动平均包络自动压低 BGM，说话清晰、停顿处音乐自然托起。
- **UI 动作音效**：在弹窗、点击、推镜、盖章、报错修复、打勾处精准点位叠加轻脆 Freesound CC0 音效（经 `time_map.json` 自动重映射时间戳）。
- **响度标准化**：导出前统一经 FFmpeg `loudnorm=I=-16:TP=-1.5:LRA=11` → `AAC 192kbps 44.1kHz Stereo` + `-movflags +faststart`。
