import bpy
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

def _resolve_proj():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--project" in argv:
        return Path(argv[argv.index("--project") + 1]).resolve()
    return Path(os.environ.get("PROJECT_DIR", ".")).resolve()

PROJ = _resolve_proj()
BLEND_PATH = PROJ / "03_视觉设计" / "blender" / "mc_host_ep05.blend"
TC_PATH = PROJ / "02_配音" / "timecodes.json"
ENV_PATH = PROJ / "02_配音" / "envelope.json"
AUDIO_WAV = PROJ / "02_配音" / ("narration_v1.wav" if (PROJ / "02_配音" / "narration_v1.wav").exists() else "口播配音_v1.wav")
OUT_ROOT = PROJ / "03_视觉设计" / "blender" / "renders"
OUT_ROOT.mkdir(parents=True, exist_ok=True)

FPS = 30
U = 0.056
EYE_Z = 3.85 * U
MOUTH_Z = 1.72 * U


def deg(a):
    return math.radians(a)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def build_spectral_visemes(wav_path: Path):
    """
    TRUE AUDIO-TO-VISEME SPECTRAL ANALYZER (from 44.1kHz WAV):
    Instead of keeping the mouth stuck wide open during continuous speech, we analyze
    short 40ms Hann-windowed FFT bands per 30fps frame:
      - Low vowel band (150-750 Hz, 'o/u') -> rounder narrower mouth (sx smaller, sz medium-open)
      - Mid vowel band (750-2400 Hz, 'a/e') -> natural open mouth (sx normal, sz open)
      - High sibilant/vowel band (2400-7000 Hz, 'i/s/x/ch') -> wider thinner mouth (sx wider, sz thin!)
      - Syllable-relative local-contrast normalization -> catches EVERY consonant dip so the mouth
        naturally opens & closes on every Chinese syllable (4-5 Hz cadence) instead of freezing wide open!
    Returns per-frame arrays: mouth_sx, mouth_sz, phrase_env, silent_hold.
    """
    wf = wave.open(str(wav_path), "rb")
    sr = wf.getframerate()
    ch = wf.getnchannels()
    raw = wf.readframes(wf.getnframes())
    wf.close()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, ch).mean(axis=1) / 32768.0
    n_frames = int(math.ceil(len(x) / float(sr) * FPS))

    win_len = 2048  # ~46ms window at 44.1kHz
    hann = np.hanning(win_len).astype(np.float32)
    freqs = np.fft.rfftfreq(win_len, d=1.0 / sr)
    m_low = (freqs >= 140) & (freqs < 750)
    m_mid = (freqs >= 750) & (freqs < 2400)
    m_hi  = (freqs >= 2400) & (freqs < 7000)

    e_tot = np.zeros(n_frames, dtype=np.float32)
    r_low = np.zeros(n_frames, dtype=np.float32)
    r_mid = np.zeros(n_frames, dtype=np.float32)
    r_hi  = np.zeros(n_frames, dtype=np.float32)

    step = sr / float(FPS)
    for f in range(n_frames):
        center = int(round((f + 0.5) * step))
        a = center - win_len // 2
        b = a + win_len
        seg = np.zeros(win_len, dtype=np.float32)
        sa, sb = max(0, a), min(len(x), b)
        if sb > sa:
            seg[sa - a : sb - a] = x[sa:sb]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        e_tot[f] = rms
        spec = np.abs(np.fft.rfft(seg * hann))
        lo = float(np.mean(spec[m_low]))
        mi = float(np.mean(spec[m_mid]))
        hi = float(np.mean(spec[m_hi]))
        s = lo + mi + hi + 1e-6
        r_low[f] = lo / s
        r_mid[f] = mi / s
        r_hi[f]  = hi / s

    # Compute local 0.5s running peak so syllable dips inside continuous speech stand out cleanly!
    pad_e = np.pad(e_tot, (8, 8), mode='edge')
    local_peak = np.array([max(0.05, float(np.percentile(pad_e[i:i+17], 88))) for i in range(n_frames)], dtype=np.float32)
    # Relative syllable articulation (drops cleanly to ~0.1-0.2 on consonants between Chinese characters!)
    syl = np.clip((e_tot / local_peak - 0.14) / 0.78, 0.0, 1.0)
    # Gate genuine silence
    voice_gate = np.clip((e_tot - 0.012) / 0.025, 0.0, 1.0)
    syl = (syl ** 1.25) * voice_gate

    # Target viseme (width sx, height sz) from spectral bands + syllable peak!
    raw_sz = np.zeros(n_frames, dtype=np.float32)
    raw_sx = np.zeros(n_frames, dtype=np.float32)
    for f in range(n_frames):
        v = float(syl[f])
        # Vowel openness: 'a/e' (mid) opens widest vertically; 'o/u' (low) narrows X into cute 'O'; 'i/s' (hi) widens X & flattens Z!
        open_h = v * (0.35 + 0.85 * float(r_mid[f]) + 0.55 * float(r_low[f]) - 0.45 * float(r_hi[f]))
        raw_sz[f] = max(0.14, min(1.05, 0.15 + open_h * 0.92))
        width_x = 0.78 + v * (0.32 * float(r_hi[f]) + 0.16 * float(r_mid[f]) - 0.34 * float(r_low[f]))
        raw_sx[f] = max(0.56, min(1.12, width_x))

    # Crisp natural jaw inertia (fast enough to hit every Chinese syllable cleanly, smooth enough for zero jitter!)
    mouth_sz = [0.15] * n_frames
    mouth_sx = [0.78] * n_frames
    cz, cx = 0.15, 0.78
    for f in range(n_frames):
        tz, tx = float(raw_sz[f]), float(raw_sx[f])
        cz += (tz - cz) * (0.58 if tz > cz else 0.42)
        cx += (tx - cx) * 0.45
        mouth_sz[f] = cz
        mouth_sx[f] = cx

    # Slow phrase energy for grounded low-frequency head nod
    phrase_env = [0.0] * n_frames
    p = 0.0
    for f in range(n_frames):
        p += (float(voice_gate[f]) - p) * 0.08
        phrase_env[f] = p

    # Detect genuine quiet pauses (>= 0.32s) -> switch smoothly to cute resting smile
    quiet = [float(e_tot[f]) < 0.014 for f in range(n_frames)]
    silent_hold = [False] * n_frames
    run_start = None
    for i in range(n_frames + 1):
        is_q = quiet[i] if i < n_frames else False
        if is_q and run_start is None:
            run_start = i
        elif not is_q and run_start is not None:
            if i - run_start >= 10:
                for k in range(run_start, i):
                    silent_hold[k] = True
            run_start = None

    return mouth_sx, mouth_sz, phrase_env, silent_hold


def get_pose_state(action, local_t, global_t, phrase_e):
    """
    Clean low-frequency, spring-friendly target poses (ZERO high-frequency audio jitter!).
    Right-hand rule: arm hangs along -Z, NEGATIVE rot_x swings arm FORWARD (-Y).
    """
    breath = math.sin(global_t * 1.9)
    # Gentle, natural speaker head drift (slow & grounded like reference orange cat!)
    gentle_nod = -phrase_e * 3.8 * (0.5 + 0.5 * math.sin(global_t * 2.8))
    gentle_tilt = math.sin(global_t * 0.95) * 3.8
    gentle_turn = math.sin(global_t * 0.62) * 4.5

    torso = [breath * 1.2 - phrase_e * 1.2, 0.0, math.sin(global_t * 0.55) * 1.5]
    head = [-2.0 + breath * 1.4 + gentle_nod, gentle_tilt, gentle_turn]
    arm_l = [-34.0 + breath * 1.5, 12.0, 8.0]
    fa_l  = [-44.0, -6.0, -8.0]
    arm_r = [-34.0 + breath * 1.5, -12.0, -8.0]
    fa_r  = [-44.0, 6.0, 8.0]
    eye = "Normal"
    hand_l = "Open"
    hand_r = "Open"

    if action == "click_excited":
        torso = [-4.0 + breath * 1.1, 0.0, 2.5]
        head = [-3.5 + gentle_nod, 3.0 + math.sin(local_t * 1.4) * 1.8, -6.0 + math.sin(local_t * 1.6) * 2.2]
        # Hands hover ~1cm cleanly ABOVE keyboard & mouse (zero desk clip, zero floating T-Rex arms!)
        arm_l = [-40.0,  6.0,  5.0]
        fa_l  = [-50.0, -4.0, -14.0]
        click_tap = math.sin(local_t * 7.0) * 3.0 if (local_t % 1.4) < 0.7 else 0.0
        arm_r = [-41.0, -6.0, -4.0]
        fa_r  = [-49.0 + click_tap, 4.0, 8.0]

    elif action == "confused_shrug":
        shrug_w = math.sin(local_t * 2.4)
        torso = [4.5 + breath * 1.2, 0.0, math.sin(local_t * 1.3) * 2.5]
        head = [3.5, 7.5 * math.sin(local_t * 1.4), 7.5 * math.sin(local_t * 1.1)]
        arm_l = [-52.0, 36.0 + shrug_w * 4.0, 22.0]
        fa_l  = [-68.0 + shrug_w * 5.0, -24.0, -26.0]
        arm_r = [-52.0, -36.0 - shrug_w * 4.0, -22.0]
        fa_r  = [-68.0 + shrug_w * 5.0, 24.0, 26.0]
        eye = "Serious"

    elif action == "point_one":
        # Smooth, rhythmic, low-frequency emphasis bounce (like a confident presenter, zero buzz!)
        bounce = math.sin(local_t * 2.9) * (3.2 + phrase_e * 2.5)
        torso = [-2.0 + breath * 1.1, 0.0, -2.5]
        head = [-2.5 + gentle_nod, 4.0 + math.sin(local_t * 1.1) * 2.2, -3.5 + math.sin(local_t * 0.8) * 2.5]
        arm_l = [-38.0, 12.0, 8.0]
        fa_l  = [-44.0, -8.0, -10.0]
        arm_r = [-62.0 + bounce * 0.45, -23.0, -12.0]
        fa_r  = [-103.0 + bounce, 12.0, 14.0]
        hand_r = "PointOne"

    elif action == "point_two":
        bounce = math.sin(local_t * 2.8) * (3.0 + phrase_e * 2.2)
        torso = [-2.0 + breath * 1.1, 0.0, -2.5]
        head = [-2.5 + gentle_nod, 3.0 + math.sin(local_t * 1.1) * 2.0, -3.0]
        arm_l = [-38.0, 12.0, 8.0]
        fa_l  = [-44.0, -8.0, -10.0]
        arm_r = [-62.0 + bounce * 0.45, -23.0, -12.0]
        fa_r  = [-102.0 + bounce, 12.0, 14.0]
        hand_r = "PointTwo"

    elif action == "point_up":
        bounce = math.sin(local_t * 2.6) * 3.8
        torso = [-2.0 + breath * 1.2, 0.0, -2.0]
        head = [5.0 + gentle_nod * 0.7, 4.5 + math.sin(local_t * 1.1) * 2.0, -3.0]
        arm_l = [-36.0, 14.0, 8.0]
        fa_l  = [-46.0, -8.0, -8.0]
        arm_r = [-80.0 + bounce * 0.5, -22.0, -10.0]
        fa_r  = [-90.0 + bounce, 10.0, 12.0]
        hand_r = "PointOne"

    elif action == "point_side":
        sway = math.sin(local_t * 2.4) * 3.5
        torso = [-2.0 + breath * 1.1, 0.0, 8.0]
        head = [-2.0 + gentle_nod, -3.5, 9.0 + math.sin(local_t * 1.0) * 2.5]
        arm_l = [-52.0 + sway, 32.0, 24.0]
        fa_l  = [-58.0, -18.0, -22.0]
        arm_r = [-34.0, -12.0, -8.0]
        fa_r  = [-42.0, 6.0, 8.0]
        hand_l = "PointOne"

    elif action == "wave_dismiss":
        sweep = math.sin(local_t * 4.2) * 15.0
        torso = [-1.0 + breath * 1.1, 0.0, 4.5]
        head = [-2.0 + gentle_nod, -3.0, 4.0]
        arm_l = [-56.0, 22.0 + sweep * 0.35, 14.0 + sweep]
        fa_l  = [-72.0, -14.0, -12.0 + sweep * 0.45]
        arm_r = [-34.0, -12.0, -8.0]
        fa_r  = [-44.0, 6.0, 8.0]

    elif action == "nod_ok":
        nod = math.sin(local_t * 4.2) * 6.5
        torso = [-3.0 + breath * 1.2, 0.0, -2.0]
        head = [-3.5 + nod, 2.5, -2.0]
        arm_l = [-36.0, 14.0, 8.0]
        fa_l  = [-44.0, -8.0, -8.0]
        arm_r = [-58.0 + nod * 0.35, -22.0, -10.0]
        fa_r  = [-96.0 + nod * 0.4, 14.0, 16.0]
        hand_r = "ThumbsUp"
        eye = "Happy"

    elif action == "shrug_both":
        w = math.sin(local_t * 3.0) * 5.0
        torso = [2.0 + breath * 1.2, 0.0, math.sin(local_t * 1.5) * 2.5]
        head = [-1.0 + gentle_nod, 5.0 * math.sin(local_t * 1.6), math.sin(local_t * 1.2) * 4.0]
        arm_l = [-54.0 + w * 0.45, 34.0, 24.0]
        fa_l  = [-72.0 + w, -24.0, -26.0]
        arm_r = [-54.0 - w * 0.45, -34.0, -24.0]
        fa_r  = [-72.0 - w, 24.0, 26.0]
        eye = "Happy" if (local_t % 3.2) < 1.6 else "Normal"

    elif action == "typing":
        t_l = math.sin(local_t * 11.5) * 4.5
        t_r = math.sin(local_t * 11.5 + math.pi) * 4.5
        torso = [-5.0 + breath * 1.0, 0.0, 0.0]
        head = [-7.5 + gentle_nod * 0.6, math.sin(local_t * 1.8) * 2.2, -5.0 + math.sin(local_t * 1.1) * 3.5]
        arm_l = [-40.0 + t_l * 0.25,  6.0,  6.0]
        fa_l  = [-50.0 + t_l, -4.0, -15.0]
        arm_r = [-40.0 + t_r * 0.25, -6.0, -6.0]
        fa_r  = [-50.0 + t_r,  4.0,  15.0]

    elif action == "no_cross":
        shake = math.sin(local_t * 5.2) * 11.0
        pulse = math.sin(local_t * 4.0) * 3.0
        torso = [2.5 + breath * 1.0, 0.0, 0.0]
        head = [-2.0, shake * 0.22, shake]
        arm_l = [-66.0 + pulse, 16.0, -28.0]
        fa_l  = [-88.0, -32.0, -38.0]
        arm_r = [-60.0 - pulse, -16.0, 28.0]
        fa_r  = [-88.0, 32.0, 38.0]
        eye = "Serious"

    elif action == "stop_wait":
        # Urgent lean-in + BOTH hands pushed forward ("别关页面！等等！")
        push = math.sin(local_t * 6.0) * 4.5
        torso = [-10.0 + breath * 1.2, 0.0, 0.0]
        head = [3.0 + gentle_nod, math.sin(local_t * 2.5) * 3.0, 0.0]
        arm_l = [-78.0 + push, 18.0, 12.0]
        fa_l  = [-68.0 + push, -8.0, -8.0]
        arm_r = [-78.0 + push, -18.0, -12.0]
        fa_r  = [-68.0 + push, 8.0, 8.0]

    elif action == "lean_wow":
        # Excitedly leans forward toward camera with lifted open hands ("已经开源了！")
        torso = [-9.0 + breath * 1.2, 0.0, -3.0]
        head = [4.0 + gentle_nod, 4.5, -2.0]
        arm_l = [-64.0, 26.0, 18.0]
        fa_l  = [-82.0, -16.0, -18.0]
        arm_r = [-64.0, -26.0, -18.0]
        fa_r  = [-82.0, 16.0, 18.0]

    elif action == "point_up_ring":
        # Looks up glancing at floating 3-min timer / badge while pointing HIGH UP!
        bounce = math.sin(local_t * 3.6) * 4.0
        torso = [-3.0 + breath * 1.1, 0.0, -4.0]
        head = [11.0 + gentle_nod * 0.6, 5.5, -5.0]
        arm_l = [-36.0, 14.0, 8.0]
        fa_l  = [-44.0, -8.0, -8.0]
        arm_r = [-96.0 + bounce * 0.5, -26.0, -12.0]
        fa_r  = [-82.0 + bounce, 10.0, 10.0]
        hand_r = "PointOne"

    elif action == "count_hands":
        # Dynamic presenter alternating left/right open gestures ("GitHub、开源和 Skill")!
        phase = int(local_t / 0.85) % 3
        sw = math.sin(local_t * 4.5) * 5.0
        if phase == 0:
            torso = [-3.0, 0.0, -6.0]
            head = [-2.0 + gentle_nod, 5.0, -7.0]
            arm_r = [-64.0 + sw, -32.0, -24.0]
            fa_r  = [-76.0, 20.0, 22.0]
            arm_l = [-36.0, 14.0, 8.0]
            fa_l  = [-46.0, -8.0, -8.0]
        elif phase == 1:
            torso = [-3.0, 0.0, 6.0]
            head = [-2.0 + gentle_nod, -5.0, 7.0]
            arm_l = [-64.0 + sw, 32.0, 24.0]
            fa_l  = [-76.0, -20.0, -22.0]
            arm_r = [-36.0, -14.0, -8.0]
            fa_r  = [-46.0, 8.0, 8.0]
        else:
            torso = [-4.0, 0.0, 0.0]
            head = [-1.0 + gentle_nod, 2.0, 0.0]
            arm_l = [-62.0 + sw, 30.0, 22.0]
            fa_l  = [-74.0, -18.0, -20.0]
            arm_r = [-62.0 - sw, -30.0, -22.0]
            fa_r  = [-74.0, 18.0, 20.0]

    elif action == "think_chin":
        # Classic curious thinking pose: head tilted, right hand gently raised near chin!
        torso = [2.0 + breath * 1.0, 0.0, 5.0]
        head = [3.0, 10.0 + math.sin(local_t * 1.5) * 2.5, 8.0]
        arm_l = [-38.0, 10.0, -18.0]
        fa_l  = [-68.0, -22.0, -26.0]
        arm_r = [-64.0, -10.0, 22.0]
        fa_r  = [-106.0, 24.0, 26.0]

    elif action == "eureka_point":
        # Pops upright enthusiastically pointing high up at SKILL.md!
        bounce = math.sin(local_t * 4.5) * 4.5
        torso = [-4.0 + breath * 1.1, 0.0, -4.0]
        head = [8.0 + gentle_nod * 0.6, -4.0, -3.0]
        arm_l = [-44.0, 22.0, 14.0]
        fa_l  = [-58.0, -12.0, -12.0]
        arm_r = [-98.0 + bounce * 0.5, -24.0, -10.0]
        fa_r  = [-80.0 + bounce, 10.0, 10.0]
        hand_r = "PointOne"
        eye = "Happy"

    elif action == "turn_hook":
        # Dramatic chair-turn toward camera + confident pointer ("重点来了！")
        torso = [-5.0 + breath * 1.1, 0.0, -12.0]
        head = [-2.0 + gentle_nod, 4.0, -14.0]
        arm_l = [-42.0, 16.0, 10.0]
        fa_l  = [-52.0, -10.0, -10.0]
        arm_r = [-72.0, -26.0, -16.0]
        fa_r  = [-96.0, 14.0, 14.0]
        hand_r = "PointOne"

    elif action == "wave_no_both":
        # Energetic both-hands waving side-to-side rejecting ("千万别自己硬啃！")
        w = math.sin(local_t * 7.5) * 16.0
        torso = [3.0 + breath * 1.0, 0.0, 0.0]
        head = [-1.0, math.sin(local_t * 5.0) * 4.0, math.sin(local_t * 6.0) * 10.0]
        arm_l = [-64.0, 26.0 + w * 0.3, 16.0 + w]
        fa_l  = [-88.0, -16.0 - w * 0.6, -14.0]
        arm_r = [-64.0, -26.0 - w * 0.3, -16.0 - w]
        fa_r  = [-88.0, 16.0 + w * 0.6, 14.0]
        eye = "Serious"

    elif action == "typing_burst":
        # Turns intently into desk, rapid alternating keyboard typing cleanly ABOVE keycaps!
        t_l = math.sin(local_t * 14.0) * 5.0
        t_r = math.sin(local_t * 14.0 + math.pi) * 5.0
        torso = [-5.5 + breath * 1.0, 0.0, 3.0]
        head = [-8.5 + gentle_nod * 0.5, math.sin(local_t * 2.2) * 2.5, -7.0 + math.sin(local_t * 1.5) * 3.5]
        arm_l = [-41.0 + t_l * 0.25,  6.0,  6.0]
        fa_l  = [-50.0 + t_l, -4.0, -15.0]
        arm_r = [-41.0 + t_r * 0.25, -6.0, -6.0]
        fa_r  = [-50.0 + t_r,  4.0,  15.0]

    elif action == "warn_lean":
        # Leans boldly into camera wagging warning finger ("九成新手都会踩的大坑！")
        wag = math.sin(local_t * 8.5) * 12.0
        torso = [-10.0 + breath * 1.0, 0.0, -3.0]
        head = [-3.0 + gentle_nod, -3.0, -2.0]
        arm_l = [-40.0, 16.0, 10.0]
        fa_l  = [-50.0, -8.0, -8.0]
        arm_r = [-78.0, -20.0, -10.0]
        fa_r  = [-92.0, 12.0 + wag, 12.0]
        hand_r = "PointOne"
        eye = "Serious"

    elif action == "proud_open":
        # Warm welcoming double open arms + happy eyes
        w = math.sin(local_t * 3.2) * 5.0
        torso = [-4.0 + breath * 1.2, 0.0, 0.0]
        head = [-1.0 + gentle_nod, math.sin(local_t * 1.8) * 4.5, 0.0]
        arm_l = [-60.0 + w, 34.0, 26.0]
        fa_l  = [-72.0, -22.0, -24.0]
        arm_r = [-60.0 - w, -34.0, -26.0]
        fa_r  = [-72.0, 22.0, 24.0]
        eye = "Happy"

    elif action == "thumbs_to_wave":
        # Big happy double-hand enthusiastic goodbye wave!
        w = math.sin(local_t * 7.2) * 18.0
        torso = [-3.0 + breath * 1.2, 0.0, math.sin(local_t * 3.0) * 4.0]
        head = [-1.0 + gentle_nod, 6.0 * math.sin(local_t * 2.6), 0.0]
        arm_l = [-84.0, 36.0 + w * 0.25, 20.0]
        fa_l  = [-94.0, -18.0 - w, -16.0]
        arm_r = [-84.0, -36.0 - w * 0.25, -20.0]
        fa_r  = [-94.0, 18.0 + w, 16.0]
        eye = "Happy"

    elif action == "wave_bye":
        wave = math.sin(local_t * 5.8) * 16.0
        torso = [-2.0 + breath * 1.2, 0.0, -3.0]
        head = [-2.0 + gentle_nod, 5.5 + math.sin(local_t * 2.0) * 3.0, -4.0]
        arm_l = [-36.0, 14.0, 8.0]
        fa_l  = [-44.0, -8.0, -8.0]
        arm_r = [-72.0, -34.0 - wave * 0.25, -16.0]
        fa_r  = [-98.0, 18.0 + wave, 18.0]
        eye = "Happy"

    return {
        "torso": torso, "head": head,
        "arm_l": arm_l, "fa_l": fa_l,
        "arm_r": arm_r, "fa_r": fa_r,
        "eye": eye, "hand_l": hand_l, "hand_r": hand_r,
    }


def set_vis_group(names, active_name):
    for n in names:
        obj = bpy.data.objects[n]
        obj.scale = (1.0, 1.0, 1.0) if n == active_name else (0.0001, 0.0001, 0.0001)


def blink_openness(frame_idx):
    """
    Smooth 8-frame organic blink curve (identical to reference cat's creamy squint-blink!):
    Returns 1.0 (fully open) down to 0.10 (closed) over 8 frames every ~3.4s.
    """
    phase = (frame_idx + 24) % 102
    curve = (0.72, 0.34, 0.10, 0.10, 0.28, 0.64, 0.90)
    if 0 <= phase < len(curve):
        return curve[phase]
    return 1.0


def apply_frame_pose(state, m_sx, m_sz, is_quiet_hold, frame_idx):
    bpy.data.objects["Rig_Torso"].rotation_euler = tuple(deg(a) for a in state["torso"])
    bpy.data.objects["Rig_Head"].rotation_euler  = tuple(deg(a) for a in state["head"])
    bpy.data.objects["Rig_Arm_L"].rotation_euler = tuple(deg(a) for a in state["arm_l"])
    bpy.data.objects["Rig_Forearm_L"].rotation_euler = tuple(deg(a) for a in state["fa_l"])
    bpy.data.objects["Rig_Arm_R"].rotation_euler = tuple(deg(a) for a in state["arm_r"])
    bpy.data.objects["Rig_Forearm_R"].rotation_euler = tuple(deg(a) for a in state["fa_r"])

    # ---- SMOOTH CONTINUOUS EYES & 8-FRAME BLINK ----
    eye_mode = state["eye"]
    set_vis_group(["Eyes_Normal", "Eyes_Blink", "Eyes_Happy", "Eyes_Serious"], f"Eyes_{eye_mode}")
    bo = blink_openness(frame_idx)
    if eye_mode == "Normal":
        for side in ("L", "R"):
            bpy.data.objects[f"Eye_Sclera_{side}"].scale = (1.0, 1.0, bo)
            bpy.data.objects[f"Eye_Pupil_{side}"].scale  = (1.0, 1.0, bo)
            bpy.data.objects[f"Eye_Glint_{side}"].scale  = (1.0 if bo > 0.45 else 0.0001, 1.0, bo if bo > 0.45 else 0.0001)
            bpy.data.objects[f"Brow_Norm_{side}"].location.z = EYE_Z + (1.25 - 0.18 * (1.0 - bo)) * U
    elif eye_mode == "Serious":
        for side in ("L", "R"):
            bpy.data.objects[f"Eye_SerW_{side}"].scale = (1.0, 1.0, bo)
            bpy.data.objects[f"Eye_SerP_{side}"].scale = (1.0, 1.0, bo)
            bpy.data.objects[f"Eye_SerG_{side}"].scale = (1.0 if bo > 0.45 else 0.0001, 1.0, bo if bo > 0.45 else 0.0001)

    # ---- SPECTRAL VISEME MOUTH (NATURAL SYLLABLE RHYTHM + O/A/EE WIDTH-HEIGHT!) ----
    if is_quiet_hold and m_sz < 0.22:
        rest_name = "Mouth_Flat" if eye_mode == "Serious" else "Mouth_Closed"
        set_vis_group(["Mouth_Closed", "Mouth_Half", "Mouth_Open", "Mouth_Flat"], rest_name)
    else:
        set_vis_group(["Mouth_Closed", "Mouth_Half", "Mouth_Open", "Mouth_Flat"], "Mouth_Open")
        m_in = bpy.data.objects["M_Open_In"]
        m_tng = bpy.data.objects["M_Open_Tng"]
        m_teeth = bpy.data.objects.get("M_Open_Teeth")
        m_in.scale = (m_sx, 1.0, m_sz)
        # Subtle upper teeth peek cleanly only when mouth opens > 0.42
        if m_teeth is not None:
            tv = max(0.0001, min(1.0, (m_sz - 0.36) / 0.40))
            m_teeth.scale = (m_sx * 0.92, 1.0, max(0.0001, tv * 0.85))
            m_teeth.location.z = MOUTH_Z + (0.31 * m_sz) * U
        # Subtle inner tongue only peeks slightly at deep open vowels
        t_vis = max(0.0001, min(1.0, (m_sz - 0.45) / 0.45))
        m_tng.scale = (m_sx * 0.80, 1.0, max(0.0001, t_vis * 0.72))
        m_tng.location.z = MOUTH_Z - (0.28 * m_sz) * U

    # Swappable hands
    set_vis_group(["Hand_L_Open", "Hand_L_PointOne", "Hand_L_PointTwo", "Hand_L_ThumbsUp"], f"Hand_L_{state['hand_l']}")
    set_vis_group(["Hand_R_Open", "Hand_R_PointOne", "Hand_R_PointTwo", "Hand_R_ThumbsUp"], f"Hand_R_{state['hand_r']}")


def damp_state(prev_s, target_s, alpha=0.20):
    """Exponential spring damper so joint transitions glide smoothly with zero snap."""
    if prev_s is None:
        return target_s
    out = {}
    for k in ("torso", "head", "arm_l", "fa_l", "arm_r", "fa_r"):
        out[k] = [lerp(prev_s[k][i], target_s[k][i], alpha) for i in range(3)]
    for k in ("eye", "hand_l", "hand_r"):
        out[k] = target_s[k]
    return out


def enable_cycles_gpu(scene, samples):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    scene.render.use_persistent_data = True
    backend = None
    prefs = bpy.context.preferences.addons.get('cycles')
    if prefs:
        cprefs = prefs.preferences
        for dev_type in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == dev_type]
                if gpus:
                    for d in cprefs.devices:
                        d.use = (d.type == dev_type)
                    backend = dev_type
                    break
            except Exception:
                continue
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    if backend == 'OPTIX':
        try:
            scene.cycles.denoiser = 'OPTIX'
            scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        except TypeError:
            pass
    else:
        try:
            scene.cycles.denoiser = 'OPENIMAGEDENOISE'
            scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        except TypeError:
            pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False


# Beat-by-beat physical acting choreography across the entire 169s episode!
# Every 1.5s - 3.0s the character performs a distinct, script-motivated physical beat (NEVER sits frozen!)
CHOREO_BEATS = [
    # D01 opening (0.00 - 4.27)
    (0.00,  "click_excited"),
    (2.05,  "lean_wow"),
    # D01b corner PIP (4.27 - 9.69)
    (4.27,  "confused_shrug"),
    (6.95,  "wave_no_both"),
    # D01c 3-min promise (9.69 - 17.20): 4 crisp beats in 7.5s!
    (9.68,  "stop_wait"),       # "别关页面！"
    (10.85, "point_up_ring"),   # "今天用不到三分钟"
    (12.55, "count_hands"),     # "彻底搞懂 GitHub、开源和 Skill 到底是什么"
    (14.65, "nod_ok"),          # "再带你走一遍零基础万能上手流程"
    # D02 concepts corner PIP (17.20 - 42.96)
    (17.20, "point_one"),
    (21.20, "point_side"),
    (25.20, "count_hands"),
    (28.42, "point_two"),
    (32.80, "think_chin"),
    (36.74, "nod_ok"),
    (39.80, "proud_open"),
    # D03a Skill closeup (42.96 - 48.53)
    (42.95, "think_chin"),      # "那最近天天刷到的 Skill 又是什么？"
    (45.55, "eureka_point"),    # "写给 AI Agent 的一套操作说明书！"
    # D03b corner PIP (48.53 - 59.16)
    (48.53, "shrug_both"),
    (52.20, "count_hands"),
    (56.10, "nod_ok"),
    # D04 GitHub walkthrough corner PIP (59.16 - 91.18)
    (59.16, "wave_dismiss"),
    (63.20, "point_two"),
    (65.71, "point_one"),
    (69.50, "count_hands"),
    (74.30, "wave_dismiss"),
    (77.81, "point_two"),
    (81.80, "count_hands"),
    (87.50, "point_side"),
    # D05a 3/4 wide desk (91.18 - 104.23): 4 vivid beats!
    (91.18, "turn_hook"),       # "重点来了！"
    (93.60, "wave_no_both"),    # "满屏英文看不明白…千万别自己硬啃！"
    (97.25, "typing_burst"),    # "直接把 GitHub 链接…发给你正在用的 AI Agent"
    (102.0, "click_excited"),   # "让它帮你干三件事"
    # D05b AI workbench corner PIP (104.23 - 113.52)
    (104.22, "point_one"),
    (107.20, "point_two"),
    (109.86, "nod_ok"),
    # D05c Download ZIP pitfall closeup (113.52 - 120.65)
    (113.51, "warn_lean"),      # "九成新手都会踩的大坑！"
    (116.40, "no_cross"),       # "千万别点 Download ZIP！"
    # D05d split & error fix corner PIP (120.65 - 138.49)
    (120.65, "wave_no_both"),
    (124.24, "point_side"),
    (127.80, "nod_ok"),
    (130.60, "shrug_both"),
    (134.40, "proud_open"),
    # D06a slider & 5 steps corner PIP (138.49 - 157.75)
    (138.48, "lean_wow"),
    (143.00, "nod_ok"),
    (147.25, "point_one"),
    (150.43, "count_hands"),
    (154.50, "nod_ok"),
    # D06b outro (157.75 - 169.28)
    (157.75, "proud_open"),     # "掌握这五步，三分钟都能直接用上"
    (162.03, "point_up_ring"),  # "下一期我带你直接去 GitHub 淘金"
    (165.40, "thumbs_to_wave"), # "点赞收藏，我们下期见！"
]


def action_at_beat(t_sec):
    cur_t, cur_act = CHOREO_BEATS[0]
    for bt, bact in CHOREO_BEATS:
        if t_sec >= bt:
            cur_t, cur_act = bt, bact
        else:
            break
    return cur_act, max(0.0, t_sec - cur_t)


def render_clip(name, cam_name, start_s, end_s, sentences, mouth_sx, mouth_sz, phrase_env, silent_hold,
                res_x, res_y, transparent, samples, out_ext="mp4", audio_mux=False, render_fps=30):
    scene = bpy.context.scene
    studio_col = bpy.data.collections["Studio_Set"]
    cam = bpy.data.objects[cam_name]
    base_cam_loc = cam.location.copy()

    enable_cycles_gpu(scene, samples)
    scene.camera = cam
    studio_col.hide_render = transparent
    scene.render.film_transparent = transparent
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'

    f_start = max(0, int(round(start_s * render_fps)))
    f_end = max(f_start + 1, int(round(end_s * render_fps)))
    n_frames = f_end - f_start

    frame_dir = OUT_ROOT / f"_frames_{name}"
    frame_dir.mkdir(parents=True, exist_ok=True)
    for old in frame_dir.glob("*.png"):
        old.unlink()

    print(f"[RENDER v5] {name}: cam={cam_name}, {start_s:.2f}s..{end_s:.2f}s ({n_frames}f @{render_fps}fps) {res_x}x{res_y} alpha={transparent}", flush=True)

    smoothed_state = None
    for i in range(n_frames):
        gt = (f_start + i) / float(render_fps)
        gf30 = min(len(mouth_sz) - 1, max(0, int(round(gt * FPS))))
        act, local_t = action_at_beat(gt)
        target_s = get_pose_state(act, local_t, gt, phrase_env[gf30])
        smoothed_state = damp_state(smoothed_state, target_s, alpha=0.26)

        apply_frame_pose(smoothed_state, mouth_sx[gf30], mouth_sz[gf30], silent_hold[gf30], gf30)

        if not transparent:
            prog = i / max(1, n_frames - 1)
            drift_y = 0.14 * smoothstep(prog)
            drift_x = math.sin(gt * 0.55) * 0.022
            cam.location = (base_cam_loc.x + drift_x, base_cam_loc.y + drift_y, base_cam_loc.z)
        else:
            cam.location = base_cam_loc

        scene.frame_set(i + 1)
        scene.render.filepath = str(frame_dir / f"f_{i:05d}.png")
        bpy.ops.render.render(write_still=True)

    cam.location = base_cam_loc

    out_file = OUT_ROOT / f"{name}.{out_ext}"
    if out_ext == "webm":
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(render_fps),
            "-i", str(frame_dir / "f_%05d.png"),
            "-r", str(FPS),
            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
            "-b:v", "0", "-crf", "24", "-auto-alt-ref", "0",
            str(out_file),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(render_fps),
            "-i", str(frame_dir / "f_%05d.png"),
        ]
        if audio_mux:
            cmd += ["-ss", f"{start_s:.3f}", "-t", f"{(end_s - start_s):.3f}", "-i", str(AUDIO_WAV),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart", str(out_file)]

    subprocess.run(cmd, check=True)
    for old in frame_dir.glob("*.png"):
        old.unlink()
    frame_dir.rmdir()
    print(f"[ENCODED] {out_file}", flush=True)
    return out_file


def main():
    mode = "pilot_v4"
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            mode = extra[0]

    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    tc = json.loads(TC_PATH.read_text(encoding="utf-8"))
    sentences = tc["sentences"]
    mouth_sx, mouth_sz, phrase_env, silent_hold = build_spectral_visemes(AUDIO_WAV)

    if mode == "pilot_v5":
        # Full 7.5s D01 4-beat acting showcase (stop_wait -> point_up_ring -> count_hands -> nod_ok) + v4 spectral viseme mouth!
        s3 = sentences[2]
        s4 = sentences[3]
        render_clip("pilot_v5_acting_d01", "cam_front_desk", s3["start"], s4["next_start"],
                    sentences, mouth_sx, mouth_sz, phrase_env, silent_hold,
                    720, 960, transparent=False, samples=20, out_ext="mp4", audio_mux=True, render_fps=30)
        print("PILOT_V5_DONE", flush=True)

    elif mode == "pilot_v4":
        s3 = sentences[2]
        render_clip("pilot_v4_viseme_talk", "cam_front_desk", s3["start"], s3["start"] + 4.5,
                    sentences, mouth_sx, mouth_sz, phrase_env, silent_hold,
                    720, 960, transparent=False, samples=22, out_ext="mp4", audio_mux=True, render_fps=30)
        print("PILOT_V4_DONE", flush=True)

    elif mode in ("full_3d", "full_all", "resume_all", "resume_3d"):
        ref_mtime = max(BLEND_PATH.stat().st_mtime, Path(__file__).stat().st_mtime) if mode == "resume_all" else 0.0
        shots = [
            ("shot_D01_s01_desk",    "cam_front_desk", 0.000,   sentences[0]["next_start"] + 0.15),
            ("shot_D01_s03_s04",     "cam_front_desk", sentences[2]["start"] - 0.10, sentences[3]["next_start"] + 0.10),
            ("shot_D03_s10_closeup", "cam_closeup",    sentences[9]["start"] - 0.10, sentences[9]["next_start"] + 0.10),
            ("shot_D05_s20_s21",     "cam_wide_34",    sentences[19]["start"] - 0.10, sentences[20]["next_start"] + 0.10),
            ("shot_D05_s24_nocross", "cam_closeup",    sentences[23]["start"] - 0.10, sentences[23]["next_start"] + 0.10),
            ("shot_D06_s31_s32",     "cam_front_desk", sentences[30]["start"] - 0.10, tc["duration"]),
        ]
        for sname, cam_n, t0, t1 in shots:
            out_f = OUT_ROOT / f"{sname}.mp4"
            if mode in ("resume_all", "resume_3d") and out_f.exists() and out_f.stat().st_size > 100000 and out_f.stat().st_mtime >= BLEND_PATH.stat().st_mtime:
                print(f"[SKIP UP-TO-DATE] {out_f.name}", flush=True)
                continue
            render_clip(sname, cam_n, max(0.0, t0), min(tc["duration"], t1),
                        sentences, mouth_sx, mouth_sz, phrase_env, silent_hold,
                        1080, 1440, transparent=False, samples=24, out_ext="mp4", render_fps=30)
        print("FULL_3D_V4_DONE", flush=True)

    if mode in ("full_alpha", "full_all", "resume_all"):
        bpy.data.objects["cam_front_alpha"].data.lens = 42.0
        bpy.data.objects["cam_front_alpha"].location = (0.0, -2.55, 1.18)
        alpha_shots = [
            ("alpha_D01_s02", "cam_front_alpha", sentences[1]["start"] - 0.05, sentences[1]["next_start"] + 0.05),
            ("alpha_D02",     "cam_front_alpha", sentences[4]["start"] - 0.05, sentences[8]["next_start"] + 0.05),
            ("alpha_D03",     "cam_front_alpha", sentences[10]["start"] - 0.05, sentences[11]["next_start"] + 0.05),
            ("alpha_D04",     "cam_front_alpha", sentences[12]["start"] - 0.05, sentences[18]["next_start"] + 0.05),
            ("alpha_D05_a",   "cam_front_alpha", sentences[21]["start"] - 0.05, sentences[22]["next_start"] + 0.05),
            ("alpha_D05_b",   "cam_front_alpha", sentences[24]["start"] - 0.05, sentences[26]["next_start"] + 0.05),
            ("alpha_D06",     "cam_front_alpha", sentences[27]["start"] - 0.05, sentences[29]["next_start"] + 0.05),
        ]
        for sname, cam_n, t0, t1 in alpha_shots:
            out_f = OUT_ROOT / f"{sname}.webm"
            if mode in ("resume_all", "resume_3d") and out_f.exists() and out_f.stat().st_size > 100000 and out_f.stat().st_mtime >= BLEND_PATH.stat().st_mtime:
                print(f"[SKIP UP-TO-DATE] {out_f.name}", flush=True)
                continue
            render_clip(sname, cam_n, max(0.0, t0), min(tc["duration"], t1),
                        sentences, mouth_sx, mouth_sz, phrase_env, silent_hold,
                        360, 480, transparent=True, samples=16, out_ext="webm", render_fps=30)
        print("FULL_ALPHA_V4_DONE", flush=True)


if __name__ == "__main__":
    main()
