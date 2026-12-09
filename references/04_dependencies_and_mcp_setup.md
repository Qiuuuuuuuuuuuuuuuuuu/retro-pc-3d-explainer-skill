# 04｜全部外置与内置依赖下载、安装及 Blender MCP 配置手册

本手册列出完整复现本 Skill 所需的**所有外置软件、模型权重、MCP 服务与内置 Python/Node 依赖**的官方下载地址和一键安装方式。

---

## 一、一键自动安装（推荐首选）

### Windows 10 / 11（PowerShell）
```powershell
# 仅体检，不修改任何内容
powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1

# 自动安装全部缺失依赖（Python/Node/FFmpeg/Git/Blender 4.4/uvx/Playwright+Chromium/pip包/Blender MCP插件）
powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1 -InstallMissing

# 同时自动写入 Codex 与 Antigravity 的 Blender MCP 配置，并克隆 IndexTTS 到 ./external/index-tts
powershell -ExecutionPolicy Bypass -File scripts/install_all_deps.ps1 -InstallMissing -ConfigureCodex -ConfigureAntigravity -CloneIndexTTS
```

### macOS / Linux
```bash
bash scripts/install_all_deps.sh
```

---

## 二、外置软件与工具完整官方下载地址

| 依赖 | 官方下载 / 项目地址 | Windows (`winget`) | macOS (`brew`) | Ubuntu/Debian (`apt`) |
| :--- | :--- | :--- | :--- | :--- |
| **Python 3.11** | https://www.python.org/downloads/ | `winget install Python.Python.3.11` | `brew install python@3.11` | `sudo apt install python3 python3-pip` |
| **Node.js 20 LTS** | https://nodejs.org/ | `winget install OpenJS.NodeJS.LTS` | `brew install node` | `sudo apt install nodejs npm` |
| **FFmpeg (Full)** | https://ffmpeg.org/download.html | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| **Git** | https://git-scm.com/downloads | `winget install Git.Git` | `brew install git` | `sudo apt install git` |
| **Blender 4.4 LTS** | https://www.blender.org/download/ | `winget install BlenderFoundation.Blender` | `brew install --cask blender` | `sudo snap install blender --classic` |
| **uv / uvx** | https://docs.astral.sh/uv/ | `powershell -c "irm https://astral.sh/uv/install.ps1 \| iex"` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

---

## 三、内置 Python 依赖（2D 渲染 / 真实截图 / 音频分析）

```bash
python -m pip install -r scripts/requirements.txt
python -m playwright install chromium
```
包含：`playwright>=1.48.0`、`numpy>=1.26.0`、`pillow>=10.0.0`、`scipy>=1.11.0`、`soundfile>=0.12.1`。

---

## 四、Blender MCP（`ahujasid/mcp-for-blender`）安装与配置

- **官方仓库**：https://github.com/ahujasid/mcp-for-blender
- **插件下载（自动或手动）**：
  - 下载仓库根目录的 `addon.py`（`https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/addon.py`）重命名为 `blender_mcp.py`；
  - 放入 Blender 4.4 插件目录：
    - Windows：`%APPDATA%\Blender Foundation\Blender\4.4\scripts\addons\blender_mcp.py`
    - macOS：`~/Library/Application Support/Blender/4.4/scripts/addons/blender_mcp.py`
    - Linux：`~/.config/blender/4.4/scripts/addons/blender_mcp.py`
  - 在 Blender 顶部菜单 `Edit → Preferences → Add-ons` 勾选启用 `Interface: Blender MCP`，按 `N` 打开右侧边栏 `BlenderMCP` 点击 **Connect to MCP server**（默认监听 `localhost:9876`）。
- **客户端 MCP 配置**：
  - **OpenAI Codex (`~/.codex/config.toml`)**：复制 `templates/codex_blender_mcp.toml` 追加到末尾（注意 Windows 建议写 `uvx.exe` 绝对路径，如 `C:\Users\<USER>\.local\bin\uvx.exe`）。
  - **Antigravity / Claude Code / Cursor (`mcp_config.json`)**：参考 `templates/standard_mcp_config.json`。

---

## 五、本地语音克隆引擎 IndexTTS 下载与部署（可选）

- **官方 GitHub 仓库**：https://github.com/index-tts/index-tts
- **模型权重下载**：
  - HuggingFace：https://huggingface.co/IndexTeam/IndexTTS
  - ModelScope（国内高速镜像）：https://modelscope.cn/models/IndexTeam/IndexTTS
- **快速部署命令**：
  ```bash
  git clone https://github.com/index-tts/index-tts.git
  cd index-tts
  # 建议创建独立 Python 3.10 虚拟环境并安装 CUDA PyTorch + requirements.txt
  pip install -r requirements.txt
  # 下载权重到 ./checkpoints/ 目录（含 config.yaml 与模型文件）
  ```
- **运行本 Skill 的批量合成脚本时**：请使用 IndexTTS 的专属 Python 解释器，并通过环境变量或参数传入路径：
  ```bash
  /path/to/index-tts/python scripts/synth_indextts.py \
    --tts-root /path/to/index-tts \
    --prompt-wav /path/to/reference_voice.wav \
    --script-json ./my-episode/01_文稿与分镜/lines.json \
    --project ./my-episode
  ```
- **免 GPU 替代方案**：若电脑没有独立显卡，也可直接录音导入 WAV，或用 `pip install edge-tts` 免费合成在线配音。

---

## 六、BGM 与 UI 音效获取（Freesound CC0 / CC-BY）

本仓库不内嵌第三方版权 MP3。请从 https://freesound.org/ 搜索下载以下类别的 CC0 / CC-BY 免费音频并放入项目的 `04_正式工程/audio/sfx/` 目录（或直接指定 `--sfx-dir`）：
- **2 首轻快 Lo-Fi BGM**：`bgm_act1.mp3`（前半段概念讲解）、`bgm_act2.mp3`（后半段实操避坑）
- **7 个轻脆 UI 音效**：`pop.mp3`、`bubble.mp3`、`click.mp3`、`swoosh.mp3`、`toast.mp3`、`pwr.mp3`、`bell.mp3`
- 提示：在 Freesound 搜索时筛选 `License: Creative Commons 0` 即可个人与商用零顾虑。
