# Retro PC + 3D Host Explainer Video Skill (`retro-pc-3d-explainer-skill`)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Format](https://img.shields.io/badge/Format-1080x1440%203:4%2030fps-blue.svg)](#)
[![3D Engine](https://img.shields.io/badge/Blender-4.4%20Cycles%20GPU-orange.svg)](#)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Cursor-purple.svg)](#)

一套完整的 **「复古 PC OS 桌面实操演示 + 真实网页 2× 截图 + Blender Cycles 3D 方块人演播室 + IndexTTS 语音克隆 + 自动化质检」** 3:4 竖屏知识讲解视频全流程 AI Agent Skill。

任何支持 Agent Skills 的 AI（Antigravity、Claude Code、OpenAI Codex、Cursor、Windsurf、Gemini CLI 等）拿到本仓库链接，即可**自动装齐全部内置与外置依赖**并完整复现从文稿 → 配音 → 3D 渲染 → 复古 PC 实操动效 → 自然气口剪辑 → 混音 → 自动化质检的整套制作管线。

---

## 视觉效果预览

| 零穿模 Cycles 3D 方块人演播室（正面） | 复古 PC 真实 GitHub LICENSE 实操 | 真实网页 Before / After 滑杆对比 |
| :---: | :---: | :---: |
| ![3D Studio](assets/sample_previews/01_3d_studio_noclip.png) | ![Retro LICENSE](assets/sample_previews/02_retro_license_demo.png) | ![Before After](assets/sample_previews/03_before_after_preview.png) |

---

## 核心特性

1. **彻底去 PPT 化 + 复古 PC OS 视觉统一**：常驻 `AI OS` 浅灰顶栏、LED 状态灯、深蓝绿蓝图网格桌面、Win95 `⊞` 实时走字任务栏与青框关键词高亮字幕胶囊。
2. **Playwright 2× Retina 真实网页抓取**：自动截取目标网站、GitHub 仓库、LICENSE、SKILL.md、下拉菜单与榜单的真实深色高清图，结合推镜/滚屏/毛玻璃速查器/荧光高亮做真实实操演示。
3. **2D 教程屏零人物干扰 + 全屏 3D 主播锚点**：高密度软件演示屏保持纯净无遮挡；开场、转折、避坑警示与结尾切入全屏 Blender 4.4 Cycles OptiX GPU 演播室。
4. **零穿模 3D 方块人 + 44.1kHz FFT 频谱口型**：内置精确几何间隙校验（手部悬停键盘/鼠标上方零下陷、肩缝不穿躯干、歪头不穿衣领）、暖金/电青电影布光、48 拍表演编排与音节级频谱口型。
5. **自然气口零漂移剪辑 + 广播级混音**：自动将过长 TTS 停顿（`>0.24s`）自然收紧至 `0.135s`（章节间保留 `0.28s`，转场前后 `±0.35s` 保护不断裂），叠加旁白闪避双段 BGM + UI 音效并做 `-16 LUFS` 响度标准化。
6. **交付前硬质检**：内置独立 `stillness.mjs`（检测逐帧静止、构图停滞与一帧硬切）+ 12 帧终审接触表与 `ffprobe` 自动核验。

---

## 快速安装（直接丢给你的 AI Agent）

### 方式 A：直接复制给 AI Agent（推荐零基础用户）
把下面这段话直接发给 Antigravity / Claude Code / Codex / Cursor：
```text
请读取这个 GitHub Skill 仓库：https://github.com/Qiuuuuuuuuuuuuuuuuuu/retro-pc-3d-explainer-skill
1. 先按仓库的 references/04_dependencies_and_mcp_setup.md 检查并帮我安装缺少的内置与外置依赖；
2. 将 .agents/skills/retro-pc-3d-explainer/ 装到我当前的 Agent skills 目录里；
3. 装好后，按照 SKILL.md 的 8 步流程，帮我制作一期关于【这里填你的选题】的 3:4 竖屏复古 PC + 3D 方块人讲解视频。
```

### 方式 B：命令行一键克隆与安装全部依赖
```powershell
# 1. 克隆仓库
git clone https://github.com/Qiuuuuuuuuuuuuuuuuuu/retro-pc-3d-explainer-skill.git
cd retro-pc-3d-explainer-skill

# 2. Windows 一键检查并自动安装全部外置 & 内置依赖（Python/Node/FFmpeg/Blender/Playwright/uvx/MCP）
powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1 -InstallMissing

# （可选）同时自动写入 Codex / Antigravity 的 Blender MCP 配置，并克隆本地 IndexTTS
powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1 -InstallMissing -ConfigureCodex -ConfigureAntigravity -CloneIndexTTS
```

macOS / Linux 用户：
```bash
git clone https://github.com/Qiuuuuuuuuuuuuuuuuuu/retro-pc-3d-explainer-skill.git
cd retro-pc-3d-explainer-skill
bash scripts/install_all_deps.sh
```

---

## 全部内置 & 外置依赖清单与官方下载地址

| 类别 | 依赖名称 | 官方下载 / 仓库地址 | 用途 |
| :--- | :--- | :--- | :--- |
| **外置基础运行库** | Python 3.10–3.12 | https://www.python.org/downloads/ | 渲染调度、音频处理、Blender 脚本 |
| **外置基础运行库** | Node.js 18+ LTS | https://nodejs.org/ | 运行 `stillness.mjs` 动态质检 |
| **外置基础运行库** | FFmpeg (Full Build) | https://ffmpeg.org/download.html | 视频编解码、三层合成、自然气口剪辑、`loudnorm` 混音 |
| **外置基础运行库** | Git | https://git-scm.com/downloads | 克隆 Skill 与依赖项目 |
| **外置 3D 引擎** | Blender 4.4 LTS | https://www.blender.org/download/ | Cycles OptiX/CUDA/Metal 3D 方块人与演播室渲染 |
| **外置 3D MCP** | `ahujasid/mcp-for-blender` | https://github.com/ahujasid/mcp-for-blender | 让 AI 通过 MCP 实时操作 Blender 建模、调光与预览 |
| **外置包管理器** | `uv` / `uvx` | https://docs.astral.sh/uv/getting-started/installation/ | 零冲突启动 `uvx mcp-for-blender` MCP Server |
| **外置本地 TTS（可选）** | IndexTTS | https://github.com/index-tts/index-tts | 本地零样本音色克隆配音（也支持直接用自录 WAV 或 Edge-TTS） |
| **外置音效/配乐** | Freesound (CC0/CC-BY) | https://freesound.org/ | Lo-Fi BGM 与点击/弹窗/切镜 UI 音效 |
| **内置 Python 依赖** | `playwright` + Chromium、`numpy`、`pillow`、`scipy`、`soundfile` | `pip install -r scripts/requirements.txt` | 真实网页 2× 截图、确定性逐帧渲染与音频分析混音 |

详细安装排错、Blender MCP 插件自动下载路径、IndexTTS 模型权重拉取说明见：[references/04_dependencies_and_mcp_setup.md](references/04_dependencies_and_mcp_setup.md)。

---

## 仓库目录结构

```text
retro-pc-3d-explainer-skill/
├── README.md                                        # 项目总览与快速开始
├── LICENSE                                          # MIT 开源协议
├── SKILL.md                                         # Skill 主入口规范（8 步完整 SOP）
├── .agents/skills/retro-pc-3d-explainer/SKILL.md    # 通用 Agent 自动发现标准路径
├── references/
│   ├── 01_retro_pc_design_system.md                 # 复古 PC OS 视觉与去 PPT 化设计规范
│   ├── 02_blender_3d_host_spec.md                   # Blender Cycles 零穿模方块人、打光与 FFT 口型规范
│   ├── 03_audio_tts_and_bgm_guide.md                # IndexTTS、自然气口剪辑、BGM 闪避与混音规范
│   └── 04_dependencies_and_mcp_setup.md             # 全量外置/内置依赖下载与 MCP 配置手册
├── scripts/
│   ├── install_all_deps.ps1 / install_all_deps.sh   # Windows / macOS / Linux 一键依赖安装与体检脚本
│   ├── requirements.txt                             # Python 核心依赖
│   ├── capture_web_assets.py                        # Playwright 2× Retina 真实网页截图脚本
│   ├── synth_indextts.py                            # IndexTTS 批量分句合成 + timecodes/envelope 生成
│   ├── gen_screen_textures.py                       # 3D 双屏显示器界面贴图生成器
│   ├── build_mc_host.py                             # 零穿模版 Blender 4.4 Cycles 演播室建景脚本
│   ├── render_host_clips.py                         # FFT 频谱口型 + 48 拍表演 + Cycles 断点续渲脚本
│   ├── render_ui_overlay.py                         # 多进程 Playwright 确定性 RGBA 帧渲染脚本
│   ├── compose_final.py                             # 3D + 2D 复古 PC 层合成脚本
│   ├── tighten_audio_video.py                       # 单 pass 整数帧零漂移自然气口剪辑脚本
│   ├── mix_audio.py                                 # 闪避 BGM + UI SFX + -16 LUFS 混音脚本
│   ├── stillness.mjs                                # 动态/构图/硬切自动化质检脚本
│   └── audit_contact_sheet.py                       # 12 帧终审接触表与 ffprobe 核验脚本
├── templates/
│   ├── scene_retro_pc_template.html                 # 复古 PC OS 实操动效 HTML 骨架范本
│   ├── cover_3x4_template.html                      # 3:4 竖屏封面模板
│   ├── codex_blender_mcp.toml                       # Codex MCP 配置片段
│   └── standard_mcp_config.json                     # Antigravity / Claude / Cursor 标准 JSON MCP 配置
└── assets/sample_previews/                          # 成品参考示例图
```

---

## License

MIT License — 个人与商业用途均可自由使用、修改与二次分发，保留原作者声明即可。
