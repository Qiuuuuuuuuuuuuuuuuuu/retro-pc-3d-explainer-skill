param(
    [switch]$InstallMissing,
    [switch]$ConfigureCodex,
    [switch]$ConfigureAntigravity,
    [switch]$CloneIndexTTS,
    [string]$BlenderExe = ""
)

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot  = Split-Path -Parent $ScriptDir

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " Retro PC + 3D Explainer Skill - Dependency Installer & Doctor" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

function Find-Blender {
    if ($BlenderExe -and (Test-Path $BlenderExe)) { return $BlenderExe }
    if ($env:BLENDER_EXE -and (Test-Path $env:BLENDER_EXE)) { return $env:BLENDER_EXE }
    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidates = @(
        "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe",
        "C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    return $null
}

function Find-Uvx {
    $localUvx = Join-Path $env:USERPROFILE ".local\bin\uvx.exe"
    if (Test-Path $localUvx) { return $localUvx }
    $cmd = Get-Command uvx -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Install-WingetPkg([string]$Id, [string]$Label) {
    $wg = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $wg) {
        Write-Host "  [WARN] winget not found. Please install $Label manually." -ForegroundColor Yellow
        return
    }
    Write-Host "  -> Installing $Label via winget ($Id)..." -ForegroundColor Cyan
    winget install --id $Id -e --accept-package-agreements --accept-source-agreements
}

# [1/7] Core CLI tools
Write-Host "`n[1/7] Checking core runtimes (Python / Node.js / FFmpeg / Git)..." -ForegroundColor Yellow
$pyCmd   = (Get-Command py -ErrorAction SilentlyContinue).Source
if (-not $pyCmd) { $pyCmd = (Get-Command python -ErrorAction SilentlyContinue).Source }
$nodeCmd = (Get-Command node -ErrorAction SilentlyContinue).Source
$ffCmd   = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source
$gitCmd  = (Get-Command git -ErrorAction SilentlyContinue).Source

$coreMap = @(
    @{ Name="Python 3.10+"; Val=$pyCmd;   Winget="Python.Python.3.11" },
    @{ Name="Node.js 18+";  Val=$nodeCmd; Winget="OpenJS.NodeJS.LTS" },
    @{ Name="FFmpeg";       Val=$ffCmd;   Winget="Gyan.FFmpeg" },
    @{ Name="Git";          Val=$gitCmd;  Winget="Git.Git" }
)
foreach ($item in $coreMap) {
    if ($item.Val) {
        Write-Host "  [OK] $($item.Name) -> $($item.Val)" -ForegroundColor Green
    } else {
        Write-Host "  [MISSING] $($item.Name)" -ForegroundColor Red
        if ($InstallMissing) { Install-WingetPkg $item.Winget $item.Name }
    }
}

# [2/7] Python packages + Playwright Chromium
Write-Host "`n[2/7] Checking Python packages (playwright / numpy / pillow / scipy / soundfile)..." -ForegroundColor Yellow
if ($pyCmd) {
    $miss = & $pyCmd -c "import importlib.util as u; pkgs=['playwright','numpy','PIL','scipy','soundfile']; print(','.join([p for p in pkgs if not u.find_spec(p)]))" 2>$null
    if ([string]::IsNullOrWhiteSpace($miss)) {
        Write-Host "  [OK] All Python packages installed." -ForegroundColor Green
    } else {
        Write-Host "  [MISSING] Python packages: $miss" -ForegroundColor Red
        if ($InstallMissing) {
            & $pyCmd -m pip install -r (Join-Path $ScriptDir "requirements.txt")
            & $pyCmd -m playwright install chromium
        }
    }
} else {
    Write-Host "  [SKIP] Install Python first, then re-run this script." -ForegroundColor Yellow
}

# [3/7] uv / uvx
Write-Host "`n[3/7] Checking uv / uvx (required for mcp-for-blender)..." -ForegroundColor Yellow
$uvxPath = Find-Uvx
if ($uvxPath) {
    Write-Host "  [OK] uvx -> $uvxPath" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] uvx" -ForegroundColor Red
    if ($InstallMissing) {
        Write-Host "  -> Installing uv via https://astral.sh/uv/install.ps1 ..." -ForegroundColor Cyan
        powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 | iex"
        $uvxPath = Find-Uvx
    }
}

# [4/7] Blender 4.4+
Write-Host "`n[4/7] Checking Blender 4.4+ (Cycles GPU 3D engine)..." -ForegroundColor Yellow
$bPath = Find-Blender
if ($bPath) {
    Write-Host "  [OK] Blender -> $bPath" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] Blender 4.4+ not found in standard paths (pass -BlenderExe if installed elsewhere)." -ForegroundColor Red
    if ($InstallMissing) { Install-WingetPkg "BlenderFoundation.Blender" "Blender" }
}

# [5/7] Blender MCP Addon (ahujasid/mcp-for-blender)
Write-Host "`n[5/7] Checking Blender MCP Addon (ahujasid/mcp-for-blender)..." -ForegroundColor Yellow
$addonDir  = Join-Path $env:APPDATA "Blender Foundation\Blender\4.4\scripts\addons"
$addonFile = Join-Path $addonDir "blender_mcp.py"
if (Test-Path $addonFile) {
    Write-Host "  [OK] blender_mcp.py -> $addonFile" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] $addonFile" -ForegroundColor Yellow
    if ($InstallMissing) {
        Write-Host "  -> Downloading official addon.py from github.com/ahujasid/mcp-for-blender ..." -ForegroundColor Cyan
        New-Item -ItemType Directory -Force -Path $addonDir | Out-Null
        Invoke-WebRequest -Uri "https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/addon.py" -OutFile $addonFile
        Write-Host "  [OK] Downloaded -> $addonFile (Enable in Blender: Edit > Preferences > Add-ons > Blender MCP)" -ForegroundColor Green
    }
}
if ($InstallMissing -and $uvxPath) {
    Write-Host "  -> Pre-warming uvx mcp-for-blender package cache..." -ForegroundColor Cyan
    & $uvxPath mcp-for-blender --help 2>&1 | Select-Object -First 2 | ForEach-Object { Write-Host "     $_" }
}

# [6/7] Optional MCP Client Registration (Codex / Antigravity)
Write-Host "`n[6/7] Checking AI Agent MCP configs (Codex & Antigravity)..." -ForegroundColor Yellow
$uvxForCfg = if ($uvxPath) { $uvxPath } else { "uvx" }

if ($ConfigureCodex) {
    $codexCfg = Join-Path $env:USERPROFILE ".codex\config.toml"
    if (Test-Path $codexCfg) {
        $raw = Get-Content $codexCfg -Raw -Encoding UTF8
        if ($raw -match "\[mcp_servers\.blender\]") {
            Write-Host "  [OK] Codex config.toml already has [mcp_servers.blender]" -ForegroundColor Green
        } else {
            $block = @"

[mcp_servers.blender]
command = '$uvxForCfg'
args = ["mcp-for-blender"]
startup_timeout_sec = 60

[mcp_servers.blender.env]
BLENDER_HOST = "localhost"
BLENDER_PORT = "9876"
"@
            Add-Content -Path $codexCfg -Value $block -Encoding UTF8
            Write-Host "  [OK] Added [mcp_servers.blender] to $codexCfg (restart Codex to activate)" -ForegroundColor Green
        }
    } else {
        Write-Host "  [INFO] $codexCfg not found (copy templates/codex_blender_mcp.toml manually if needed)." -ForegroundColor Gray
    }
}

if ($ConfigureAntigravity) {
    $agyCfg = Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json"
    if (Test-Path $agyCfg) {
        $json = Get-Content $agyCfg -Raw -Encoding UTF8 | ConvertFrom-Json
        if (-not $json.mcpServers) { $json | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([PSCustomObject]@{}) }
        if (-not $json.mcpServers.blender) {
            $blenderNode = [PSCustomObject]@{
                command = $uvxForCfg
                args    = @("mcp-for-blender")
                env     = [PSCustomObject]@{ BLENDER_HOST = "localhost"; BLENDER_PORT = "9876" }
            }
            $json.mcpServers | Add-Member -NotePropertyName blender -NotePropertyValue $blenderNode
            $json | ConvertTo-Json -Depth 6 | Set-Content -Path $agyCfg -Encoding UTF8
            Write-Host "  [OK] Added blender MCP to $agyCfg" -ForegroundColor Green
        } else {
            Write-Host "  [OK] Antigravity mcp_config.json already has blender MCP" -ForegroundColor Green
        }
    } else {
        Write-Host "  [INFO] $agyCfg not found (use templates/standard_mcp_config.json)." -ForegroundColor Gray
    }
}

# [7/7] Optional Local IndexTTS Setup
Write-Host "`n[7/7] Checking optional local IndexTTS voice cloning engine..." -ForegroundColor Yellow
$ttsDir = if ($env:INDEXTTS_ROOT) { $env:INDEXTTS_ROOT } else { Join-Path $RepoRoot "external\index-tts" }
if (Test-Path $ttsDir) {
    Write-Host "  [OK] IndexTTS directory found -> $ttsDir" -ForegroundColor Green
} else {
    Write-Host "  [INFO] IndexTTS not configured (set INDEXTTS_ROOT or pass -CloneIndexTTS)." -ForegroundColor Gray
    if ($CloneIndexTTS -and $gitCmd) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ttsDir) | Out-Null
        Write-Host "  -> Cloning https://github.com/index-tts/index-tts.git -> $ttsDir ..." -ForegroundColor Cyan
        git clone https://github.com/index-tts/index-tts.git $ttsDir
        Write-Host "  [NEXT] Download IndexTTS weights into $ttsDir\checkpoints from:" -ForegroundColor Yellow
        Write-Host "         https://huggingface.co/IndexTeam/IndexTTS  (or https://modelscope.cn/models/IndexTeam/IndexTTS)" -ForegroundColor Yellow
    }
}

Write-Host "`nDependency check finished!" -ForegroundColor Cyan
