import os
from pathlib import Path
from playwright.sync_api import sync_playwright

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("--project", default=os.environ.get("PROJECT_DIR", "."))
_ap.add_argument("--chrome", default="")
_args = _ap.parse_args()
OUT_DIR = Path(_args.project).resolve() / "03_视觉设计" / "blender" / "textures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME_PATH = _args.chrome or None

GITHUB_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0;font-family:"Segoe UI","Microsoft YaHei",sans-serif;}
body{width:1280px;height:760px;background:#0D1117;color:#E6EDF3;overflow:hidden;}
.top{height:64px;background:#010409;border-bottom:2px solid #21262D;display:flex;align-items:center;padding:0 28px;justify-content:space-between;}
.brand{display:flex;align-items:center;gap:14px;font-size:24px;font-weight:800;}
.pill{padding:6px 16px;border-radius:999px;background:#1F6FEB33;border:1.5px solid #388BFD;color:#79C0FF;font-size:17px;font-weight:700;}
.main{display:flex;gap:28px;padding:28px 34px;}
.left{flex:1.65;}
.right{flex:0.95;background:#161B22;border:2px solid #30363D;border-radius:16px;padding:24px;}
.bar{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;}
.btn-code{background:#238636;color:#FFF;padding:10px 24px;border-radius:10px;font-size:21px;font-weight:800;box-shadow:0 0 22px rgba(46,160,67,0.45);}
.box{background:#161B22;border:2px solid #30363D;border-radius:14px;overflow:hidden;}
.row{display:flex;justify-content:space-between;padding:15px 22px;border-bottom:1px solid #21262D;font-size:20px;}
.row.hi{background:#1F6FEB28;color:#79C0FF;font-weight:800;}
.rm{margin-top:20px;background:#161B22;border:2px solid #30363D;border-radius:14px;padding:22px;}
.code{margin-top:12px;background:#010409;border:1.5px solid #30363D;border-radius:10px;padding:14px 18px;font-family:Consolas,monospace;font-size:19px;color:#7EE787;}
.tag{display:inline-block;padding:5px 14px;border-radius:999px;background:#1F6FEB33;color:#79C0FF;font-size:16px;font-weight:700;margin:4px 4px 0 0;}
</style></head><body>
<div class="top">
  <div class="brand"><span style="color:#58A6FF;">●</span> nextlevelbuilder / <span style="color:#FFF;">ui-ux-pro-max-skill</span></div>
  <div class="pill">★ Star 24.8k · MIT</div>
</div>
<div class="main">
  <div class="left">
    <div class="bar"><span style="font-size:19px;color:#8B949E;">main ▾ · 142 commits</span><div class="btn-code">&lt;&gt; Code ▾</div></div>
    <div class="box">
      <div class="row"><span>📁 .agents/skills</span><span style="color:#8B949E;">Update spec</span></div>
      <div class="row"><span>📁 references</span><span style="color:#8B949E;">Design tokens</span></div>
      <div class="row"><span>📄 LICENSE</span><span style="color:#7EE787;">MIT License</span></div>
      <div class="row"><span>📄 README.md</span><span style="color:#8B949E;">Quickstart guide</span></div>
      <div class="row hi"><span>⚡ SKILL.md</span><span>Core AI Agent Skill</span></div>
    </div>
    <div class="rm">
      <div style="font-size:22px;font-weight:800;">📖 README.md — Quick Install</div>
      <div class="code">$ npx skills add nextlevelbuilder/ui-ux-pro-max-skill -g</div>
    </div>
  </div>
  <div class="right">
    <div style="font-size:24px;font-weight:900;margin-bottom:12px;">About</div>
    <div style="font-size:19px;line-height:1.55;color:#C9D1D9;">Anti-AI-slop design skill for Claude Code, Codex &amp; Antigravity.</div>
    <div style="margin:16px 0;">
      <span class="tag">ai-agent</span><span class="tag">skill</span><span class="tag">ui-design</span><span class="tag">opensource</span>
    </div>
    <div style="margin-top:24px;padding:16px;border-radius:12px;background:#23863626;border:1.5px solid #2EA043;color:#7EE787;font-size:19px;font-weight:800;">⚖ MIT License · Free &amp; Open</div>
  </div>
</div>
</body></html>"""

IDE_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0;font-family:Consolas,"Microsoft YaHei",monospace;}
body{width:1280px;height:760px;background:#11131C;color:#E2E8F0;display:flex;flex-direction:column;}
.tb{height:52px;background:#181B28;border-bottom:2px solid #252A3D;display:flex;align-items:center;padding:0 22px;gap:12px;}
.d{width:15px;height:15px;border-radius:50%;}
.body{flex:1;display:flex;}
.sb{width:280px;background:#151824;border-right:2px solid #252A3D;padding:22px;font-size:19px;line-height:2.1;color:#94A3B8;}
.ed{flex:1;padding:28px 34px;font-size:22px;line-height:1.75;}
.term{height:230px;background:#0B0D14;border-top:2px solid #252A3D;padding:20px 30px;font-size:20px;line-height:1.65;}
</style></head><body>
<div class="tb">
  <div class="d" style="background:#FF5F56"></div><div class="d" style="background:#FFBD2E"></div><div class="d" style="background:#27C93F"></div>
  <span style="margin-left:14px;font-size:19px;font-weight:800;color:#A5B4FC;">SKILL.md — AI Agent Workspace</span>
</div>
<div class="body">
  <div class="sb">
    <div style="color:#64748B;font-size:16px;font-weight:800;">EXPLORER</div>
    <div>▾ ui-ux-pro-max</div>
    <div style="padding-left:18px;color:#38BDF8;font-weight:800;">⚡ SKILL.md</div>
    <div style="padding-left:18px;">📄 README.md</div>
    <div style="padding-left:18px;">📄 LICENSE</div>
    <div style="padding-left:18px;">📁 scripts/</div>
  </div>
  <div style="flex:1;display:flex;flex-direction:column;">
    <div class="ed">
      <div><span style="color:#C084FC;">---</span></div>
      <div><span style="color:#38BDF8;">name:</span> <span style="color:#4ADE80;">ui-ux-pro-max</span></div>
      <div><span style="color:#38BDF8;">license:</span> <span style="color:#FDE047;">MIT</span></div>
      <div><span style="color:#C084FC;">---</span></div>
      <div style="margin-top:12px;color:#F8FAFC;font-weight:800;"># Design System Rules</div>
      <div style="color:#94A3B8;">1. Apply high-contrast studio typography</div>
      <div style="color:#94A3B8;">2. Auto-check layout &amp; spacing before render</div>
    </div>
    <div class="term">
      <div><span style="color:#38BDF8;">$</span> npx skills add ui-ux-pro-max -g</div>
      <div style="color:#4ADE80;">✓ Checking Node.js v20.11 ... OK</div>
      <div style="color:#4ADE80;">✓ Skill installed &amp; ready for AI Agent!</div>
    </div>
  </div>
</div>
</body></html>"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME_PATH, headless=True) if CHROME_PATH else p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 760})
    pg.set_content(GITHUB_HTML)
    pg.screenshot(path=str(OUT_DIR / "mon_github_ui.png"))
    pg.set_content(IDE_HTML)
    pg.screenshot(path=str(OUT_DIR / "mon_vscode_ai.png"))
    b.close()
print("TEXTURES_OK", OUT_DIR)
