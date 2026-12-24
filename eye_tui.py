import math
import os
import random
import re
import select
import shutil
import signal
import subprocess
import sys
import termios
import threading
import time
import tty
import wave
import numpy as np

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
ALT_ON = "\x1b[?1049h"
ALT_OFF = "\x1b[?1049l"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

DEV_NAME = "Khokon Talukdar"
BRAND_NAME = "CodexBD"
DEV_CONTACT = "https://www.facebook.com/Khokon.talukder.2026"
CREEPY_VOICE_PART_1 = "Welcome, Codex BD."
CREEPY_VOICE_PART_2 = "This is Codex BD."
CREEPY_VOICE_PAUSE_SEC = 1.4
CREEPY_VOICE_REPEAT_SEC = 5.0

AUDIO_DIR = os.path.expanduser("~/.codexbd_watcher_audio")
CYBER_BOOT_WAV = os.path.join(AUDIO_DIR, "cyber_boot_v2.wav")
BREACH_WAV = os.path.join(AUDIO_DIR, "breach_alert.wav")
HORROR_SCORE_WAV = os.path.join(AUDIO_DIR, "horror_score.wav")
GLITCH_WAV = os.path.join(AUDIO_DIR, "glitch_pulse.wav")
SURPRISE_WAV = os.path.join(AUDIO_DIR, "surprise_sting.wav")
JACKAL_HOWL_WAV = os.path.join(AUDIO_DIR, "jackal_howl.wav")
MONKEY_CHATTER_WAV = os.path.join(AUDIO_DIR, "monkey_chatter.wav")
GHOST_LAUGH_WAV = os.path.join(AUDIO_DIR, "ghost_laugh.wav")
CREEPY_VOICE_WAV = os.path.join(AUDIO_DIR, "creepy_voice_codexbd.wav")

TREE_LINES = [
    "│   ├── CodexBD.Core.dll",
    "│   │   ├── runtime",
    "│   │   │   ├── android-arm64",
    "│   │   │   └── native",
    "│   ├── values-bn-rBD",
    "│   ├── values-en-rUS",
    "│   ├── values-hi-rIN",
    "├── System.IO.Compression.dll",
    "│   ├── lib",
    "│   │   ├── net8.0",
    "│   │   └── netstandard2.1",
    "├── Microsoft.NETCore.App.Runtime",
    "│   ├── metadata",
    "│   │   ├── assemblies",
    "│   │   └── details",
    "└── watcher.telemetry.cfg",
]

BAYER_4X4 = np.array([
    [0,  8,  2, 10],
    [12, 4, 14,  6],
    [3, 11,  1,  9],
    [15, 7, 13,  5],
], dtype=np.float32) / 16.0 - 0.5


def write_wav_mono(path, samples, sample_rate=22050):
    clipped = np.clip(samples, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _soft_clip(x, drive=2.6):
    return np.tanh(x * drive) / math.tanh(drive)


def prepare_terrifying_audio():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    sr = 22050
    rng = np.random.default_rng(2026)

    b_dur = 4.40
    bt = np.linspace(0.0, b_dur, int(sr * b_dur), endpoint=False)
    cyber = np.zeros_like(bt)

    for tick_t in (0.08, 0.22, 0.36, 0.58, 0.74, 1.18, 1.38, 1.62, 2.25, 2.48, 3.15, 3.42):
        m = (bt >= tick_t) & (bt < tick_t + 0.04)
        lt = bt[m] - tick_t
        click = rng.normal(0.0, 0.42, size=lt.shape) * np.exp(-lt * 130.0)
        ping = 0.22 * np.sin(2.0 * np.pi * 1950.0 * lt) * np.exp(-lt * 65.0)
        cyber[m] += click + ping

    sw1 = (bt >= 0.55) & (bt < 2.20)
    t1 = bt[sw1] - 0.55
    f1 = 220.0 * ((1080.0 / 220.0) ** (t1 / 1.65))
    env1 = np.sin(np.pi * np.clip(t1 / 1.65, 0.0, 1.0)) ** 1.2
    cyber[sw1] += 0.26 * np.sin(2.0 * np.pi * np.cumsum(f1) / sr) * env1
    cyber[sw1] += 0.13 * np.sin(2.0 * np.pi * np.cumsum(f1 * 1.5) / sr) * env1

    for ch_t, ch_f in [(2.10, 523.25), (2.35, 659.25), (2.60, 783.99), (2.85, 1046.50)]:
        m = (bt >= ch_t) & (bt < ch_t + 0.25)
        lt = bt[m] - ch_t
        env = np.exp(-lt * 10.0)
        cyber[m] += 0.28 * np.sin(2.0 * np.pi * ch_f * lt) * env

    sw2 = (bt >= 3.10) & (bt < 4.00)
    t2 = bt[sw2] - 3.10
    f2 = 1360.0 * ((195.0 / 1360.0) ** (t2 / 0.90))
    cyber[sw2] += 0.22 * np.sin(2.0 * np.pi * np.cumsum(f2) / sr) * np.sin(np.pi * (t2 / 0.90))

    for bp_t, bp_f in [(4.05, 880.0), (4.22, 1318.5)]:
        m = (bt >= bp_t) & (bt < bp_t + 0.16)
        lt = bt[m] - bp_t
        env = np.exp(-lt * 16.0)
        cyber[m] += 0.42 * np.sin(2.0 * np.pi * bp_f * lt) * env

    write_wav_mono(CYBER_BOOT_WAV, _soft_clip(cyber, 1.85), sr)

    br_dur = 1.90
    brt = np.linspace(0.0, br_dur, int(sr * br_dur), endpoint=False)
    alarm = np.zeros_like(brt)
    for k in range(5):
        s_t = k * 0.34
        m = (brt >= s_t) & (brt < s_t + 0.20)
        lt = brt[m] - s_t
        f_al = 680.0 if (k % 2 == 0) else 940.0
        alarm[m] += 0.45 * np.sin(2.0 * np.pi * f_al * lt) * np.exp(-lt * 7.5)
    sub_lock = 0.55 * np.sin(2.0 * np.pi * 44.0 * brt) * np.exp(-brt * 1.8)
    write_wav_mono(BREACH_WAV, _soft_clip(alarm + sub_lock, 2.2), sr)

    dur = 16.0
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
    bar_idx = (t // 4.0).astype(int) % 4
    root_freqs = np.array([32.70, 34.65, 30.87, 32.70])[bar_idx]
    bass_env = 0.62 + 0.38 * np.exp(-((t % 4.0) * 0.7))
    sub_bass = np.sin(2.0 * np.pi * np.cumsum(root_freqs) / sr) * bass_env * 0.68

    lfo_cut = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.08 * t)
    pad = np.zeros_like(t)
    for ratio, amp in [(1.0, 0.30), (1.067, 0.26), (1.414, 0.28), (1.875, 0.22), (2.0, 0.16)]:
        det = 1.0 + 0.005 * np.sin(2.0 * np.pi * 0.15 * t + ratio * 5.0)
        pad += amp * np.sin(2.0 * np.pi * np.cumsum(root_freqs * ratio * det) / sr)
    pad *= 0.32 + 0.68 * lfo_cut

    step = (t * 3.0).astype(int)
    step_phase = (t * 3.0) % 1.0
    ost_notes = [261.63, 277.18, 261.63, 369.99, 261.63, 246.94, 277.18, 220.0]
    ost_freq = np.array([ost_notes[s % len(ost_notes)] for s in step])
    ost_env = np.exp(-step_phase * 6.0) * (0.3 + 0.7 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 0.15 * t)))
    ostinato = 0.30 * np.sin(2.0 * np.pi * ost_freq * t) * ost_env

    ring_freq = 135.0 + 35.0 * np.sin(2.0 * np.pi * 0.1 * t)
    ring = 0.20 * np.sin(2.0 * np.pi * ring_freq * t) * np.sin(2.0 * np.pi * (ring_freq * 1.501) * t) * (0.3 + 0.7 * lfo_cut)

    hb_phase = t % 1.2
    heartbeat = (
        np.exp(-((hb_phase - 0.05) ** 2) / 0.0008) * 0.72
        + np.exp(-((hb_phase - 0.20) ** 2) / 0.0012) * 0.52
    ) * np.sin(2.0 * np.pi * 42.0 * t)

    noise = rng.normal(0.0, 0.16, size=t.shape)
    noise = np.convolve(noise, np.ones(11, dtype=np.float32) / 11.0, mode="same") * (0.25 + 0.75 * (1.0 - lfo_cut))

    wail_env = np.exp(-(((t % 8.0) - 5.2) ** 2) / 0.75) * 0.24
    wail = np.sin(2.0 * np.pi * (520.0 + 190.0 * np.sin(2.0 * np.pi * 4.5 * t)) * t) * wail_env

    score = _soft_clip(sub_bass + pad + ostinato + ring + heartbeat + noise + wail, 2.75)
    write_wav_mono(HORROR_SCORE_WAV, score, sr)

    g_dur = 0.34
    gt = np.linspace(0.0, g_dur, int(sr * g_dur), endpoint=False)
    g_env = np.exp(-gt * 9.0)
    crackle = rng.choice([-1.0, 0.0, 1.0], size=gt.shape, p=[0.32, 0.36, 0.32])
    sweep = np.sin(2.0 * np.pi * (2100.0 * np.exp(-gt * 8.0) + 95.0) * gt)
    write_wav_mono(GLITCH_WAV, _soft_clip((0.55 * crackle + 0.45 * sweep) * g_env, 2.5), sr)

    s_dur = 1.15
    st = np.linspace(0.0, s_dur, int(sr * s_dur), endpoint=False)
    s_env = np.exp(-st * 3.1)
    slam = 0.65 * np.sin(2.0 * np.pi * (55.0 * np.exp(-st * 5.0) + 29.0) * st)
    cluster = (
        0.34 * np.sin(2.0 * np.pi * 311.13 * st)
        + 0.30 * np.sin(2.0 * np.pi * 329.63 * st)
        + 0.28 * np.sin(2.0 * np.pi * 440.0 * st)
        + 0.25 * np.sin(2.0 * np.pi * 622.25 * st)
    )
    write_wav_mono(SURPRISE_WAV, _soft_clip((slam + cluster) * s_env, 2.4), sr)

    h_dur = 2.2
    ht = np.linspace(0.0, h_dur, int(sr * h_dur), endpoint=False)
    h_env = np.sin(np.pi * np.clip(ht / h_dur, 0.0, 1.0)) ** 1.25
    f_curve = 430.0 + 580.0 * np.sin(np.pi * np.clip(ht / 1.35, 0.0, 1.0)) - 290.0 * np.clip((ht - 1.25) / 0.95, 0.0, 1.0)
    trem = 1.0 + 0.06 * np.sin(2.0 * np.pi * 21.0 * ht)
    phase = 2.0 * np.pi * np.cumsum(f_curve * trem) / sr
    howl = (0.50 * np.sin(phase) + 0.24 * np.sin(2.0 * phase) + 0.12 * np.sin(3.0 * phase)) * h_env
    for y_start in (1.48, 1.68, 1.88):
        ym = (ht >= y_start) & (ht < y_start + 0.11)
        lt = ht[ym] - y_start
        howl[ym] += 0.35 * np.sin(2.0 * np.pi * (1020.0 - 340.0 * (lt / 0.11)) * lt) * np.sin(np.pi * (lt / 0.11))
    write_wav_mono(JACKAL_HOWL_WAV, _soft_clip(howl, 2.0), sr)

    m_dur = 1.75
    mt = np.linspace(0.0, m_dur, int(sr * m_dur), endpoint=False)
    monkey = np.zeros_like(mt)
    bursts = [
        (0.05, 0.11, 780.0, 1320.0),
        (0.20, 0.09, 920.0, 1480.0),
        (0.34, 0.12, 660.0, 1180.0),
        (0.58, 0.10, 1050.0, 1620.0),
        (0.73, 0.11, 840.0, 1380.0),
        (0.92, 0.14, 710.0, 1210.0),
        (1.22, 0.12, 960.0, 1540.0),
        (1.40, 0.13, 620.0, 990.0),
    ]
    for s_t, dur_b, f_a, f_b in bursts:
        mask = (mt >= s_t) & (mt < s_t + dur_b)
        lt = mt[mask] - s_t
        env = np.sin(np.pi * np.clip(lt / dur_b, 0.0, 1.0)) ** 0.8
        freq = f_a + (f_b - f_a) * np.sin(2.0 * np.pi * 14.0 * lt)
        ch = 0.45 * np.sin(2.0 * np.pi * freq * lt) + 0.22 * np.sin(2.0 * np.pi * freq * 1.95 * lt)
        ch += rng.normal(0.0, 0.16, size=lt.shape)
        monkey[mask] += ch * env
    write_wav_mono(MONKEY_CHATTER_WAV, _soft_clip(monkey, 2.2), sr)

    l_dur = 2.1
    lt_all = np.linspace(0.0, l_dur, int(sr * l_dur), endpoint=False)
    laugh = np.zeros_like(lt_all)
    chuckles = [
        (0.10, 0.18, 410.0, 0.32),
        (0.36, 0.18, 445.0, 0.36),
        (0.62, 0.20, 480.0, 0.38),
        (0.90, 0.22, 430.0, 0.34),
        (1.20, 0.24, 395.0, 0.28),
        (1.52, 0.34, 350.0, 0.20),
    ]
    for s_t, dur_c, f_c, amp_c in chuckles:
        mask = (lt_all >= s_t) & (lt_all < s_t + dur_c)
        lc = lt_all[mask] - s_t
        env = np.sin(np.pi * np.clip(lc / dur_c, 0.0, 1.0)) ** 1.6
        tone = (
            0.55 * np.sin(2.0 * np.pi * f_c * lc)
            + 0.28 * np.sin(2.0 * np.pi * (f_c * 1.5) * lc)
            + 0.16 * np.sin(2.0 * np.pi * (f_c * 2.0) * lc)
        )
        air = np.convolve(rng.normal(0.0, 0.25, size=lc.shape), np.ones(19, dtype=np.float32) / 19.0, mode="same")
        laugh[mask] += (tone + air) * env * amp_c
    write_wav_mono(GHOST_LAUGH_WAV, _soft_clip(laugh, 1.9), sr)

    v_dur = 5.40
    vt = np.linspace(0.0, v_dur, int(sr * v_dur), endpoint=False)
    voice = np.zeros_like(vt)
    syllables = [
        (0.10, 0.42, 34.0, 0.68),
        (0.54, 0.38, 31.0, 0.64),
        (1.04, 0.40, 28.0, 0.68),
        (1.46, 0.34, 26.0, 0.64),
        (1.84, 0.50, 22.0, 0.76),
        (3.25, 0.36, 32.0, 0.64),
        (3.64, 0.32, 30.0, 0.60),
        (4.08, 0.42, 27.0, 0.68),
        (4.52, 0.36, 25.0, 0.64),
        (4.92, 0.46, 21.0, 0.78),
    ]
    for s_t, dur_s, f0, amp in syllables:
        m = (vt >= s_t) & (vt < min(v_dur, s_t + dur_s))
        lt = vt[m] - s_t
        env = np.sin(np.pi * np.clip(lt / max(0.01, dur_s), 0.0, 1.0)) ** 1.55
        glide = f0 * (1.0 - 0.24 * (lt / max(0.01, dur_s)))
        vib = 1.0 + 0.018 * np.sin(2.0 * np.pi * 3.8 * lt)
        phase = 2.0 * np.pi * np.cumsum(glide * vib) / sr
        sub_octave_3x = 0.95 * np.sin(0.25 * phase) + 0.85 * np.sin(0.5 * phase)
        vocal = (
            sub_octave_3x
            + 0.64 * np.sin(phase)
            + 0.26 * np.sin(2.0 * phase)
            + 0.10 * np.sin(3.0 * phase)
        )
        whisper = np.convolve(rng.normal(0.0, 0.35, size=lt.shape), np.ones(41, dtype=np.float32) / 41.0, mode="same")
        voice[m] += (vocal * 0.90 + whisper * 0.28) * env * amp

    echo = np.zeros_like(voice)
    shift = int(0.32 * sr)
    echo[shift:] = voice[:-shift] * 0.35
    abyss = 0.24 * np.sin(2.0 * np.pi * 21.0 * vt)
    write_wav_mono(CREEPY_VOICE_WAV, _soft_clip(voice + echo + abyss, 3.6), sr)


class CreepyAudioEngine:
    def __init__(self):
        self.enabled = True
        self.muted = False
        self.player = self._detect_player()
        self.tts = self._detect_tts()
        self.drone_proc = None
        self.voice_proc = None
        self._stop_event = threading.Event()
        self._voice_thread = None
        if self.player:
            prepare_terrifying_audio()
        else:
            self.enabled = False

    def _detect_player(self):
        for cmd in ("mpv", "ffplay", "play", "termux-media-player"):
            if shutil.which(cmd):
                return cmd
        return None

    def _detect_tts(self):
        for cmd in ("termux-tts-speak", "espeak", "spd-say"):
            if shutil.which(cmd):
                return cmd
        return None

    def _spawn(self, wav_path, loop=False, volume=85):
        if not self.player or not os.path.exists(wav_path):
            return None
        if self.player == "mpv":
            args = ["mpv", "--no-video", "--really-quiet", f"--volume={volume}"]
            if loop:
                args.append("--loop-file=inf")
            args.append(wav_path)
        elif self.player == "ffplay":
            args = ["ffplay", "-nodisp", "-loglevel", "quiet", "-autoexit"]
            if loop:
                args += ["-loop", "0"]
            args.append(wav_path)
        elif self.player == "play":
            args = ["play", "-q", wav_path]
            if loop:
                args += ["repeat", "9999"]
        else:
            args = ["termux-media-player", "play", wav_path]
        try:
            return subprocess.Popen(
                args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            return None

    def _speak_once(self, text, rate_termux=0.45, pitch_termux=0.22, rate_espeak=78, pitch_espeak=12):
        if self._stop_event.is_set() or not self.enabled or self.muted:
            return False
        if self.tts == "termux-tts-speak":
            cmd = ["termux-tts-speak", "-p", str(pitch_termux), "-r", str(rate_termux), text]
        elif self.tts == "espeak":
            cmd = ["espeak", "-p", str(pitch_espeak), "-s", str(rate_espeak), "-a", "180", text]
        elif self.tts == "spd-say":
            cmd = ["spd-say", "-w", "-p", "-90", "-r", "-75", text]
        else:
            return False
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            self.voice_proc = proc
            while proc.poll() is None:
                if self._stop_event.is_set() or self.muted:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                    except OSError:
                        pass
                    return False
                time.sleep(0.05)
            return proc.returncode == 0
        except OSError:
            return False

    def _voice_loop_worker(self):
        while not self._stop_event.is_set():
            if self.enabled and not self.muted:
                ok1 = self._speak_once(CREEPY_VOICE_PART_1, rate_termux=0.48, pitch_termux=0.25, rate_espeak=82, pitch_espeak=14)
                if ok1 and not self._stop_event.is_set() and not self.muted:
                    if self._stop_event.wait(CREEPY_VOICE_PAUSE_SEC):
                        break
                    self._speak_once(CREEPY_VOICE_PART_2, rate_termux=0.38, pitch_termux=0.18, rate_espeak=68, pitch_espeak=8)
                elif not ok1 and not self._stop_event.is_set() and not self.muted:
                    wp = self._spawn(CREEPY_VOICE_WAV, loop=False, volume=96)
                    if wp:
                        self.voice_proc = wp
                        while wp.poll() is None:
                            if self._stop_event.is_set() or self.muted:
                                try:
                                    os.killpg(os.getpgid(wp.pid), signal.SIGTERM)
                                except OSError:
                                    pass
                                break
                            time.sleep(0.05)
            if self._stop_event.wait(CREEPY_VOICE_REPEAT_SEC):
                break

    def start_voice_loop(self):
        if not self.enabled:
            return
        self._stop_event.clear()
        if self._voice_thread is None or not self._voice_thread.is_alive():
            self._voice_thread = threading.Thread(target=self._voice_loop_worker, daemon=True)
            self._voice_thread.start()

    def play_boot(self):
        if self.enabled and not self.muted:
            self._spawn(CYBER_BOOT_WAV, loop=False, volume=86)

    def play_breach(self):
        if self.enabled and not self.muted:
            self._spawn(BREACH_WAV, loop=False, volume=94)

    def start_drone(self):
        if not self.enabled or self.muted:
            return
        if self.drone_proc is None or self.drone_proc.poll() is not None:
            self.drone_proc = self._spawn(HORROR_SCORE_WAV, loop=True, volume=90)

    def stop_drone(self):
        self._stop_event.set()
        if self.player == "termux-media-player":
            subprocess.run(["termux-media-player", "stop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for proc in (self.drone_proc, self.voice_proc):
            if proc and proc.poll() is None:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except OSError:
                    pass
        self.drone_proc = None
        self.voice_proc = None

    def toggle_mute(self):
        if not self.enabled:
            return
        self.muted = not self.muted
        if self.muted:
            self.stop_drone()
        else:
            self.start_drone()
            self.start_voice_loop()

    def play_glitch(self):
        if self.enabled and not self.muted:
            self._spawn(GLITCH_WAV, loop=False, volume=94)

    def play_surprise(self):
        if self.enabled and not self.muted:
            self._spawn(SURPRISE_WAV, loop=False, volume=98)

    def play_jackal_howl(self):
        if self.enabled and not self.muted:
            self._spawn(JACKAL_HOWL_WAV, loop=False, volume=76)

    def play_monkey_chatter(self):
        if self.enabled and not self.muted:
            self._spawn(MONKEY_CHATTER_WAV, loop=False, volume=68)

    def play_ghost_laugh(self):
        if self.enabled and not self.muted:
            self._spawn(GHOST_LAUGH_WAV, loop=False, volume=44)

    def close(self):
        self.stop_drone()


def open_developer_profile(url=DEV_CONTACT) -> bool:
    for opener in ("termux-open-url", "xdg-open", "open", "am"):
        if not shutil.which(opener):
            continue
        if opener == "am":
            cmd = ["am", "start", "-a", "android.intent.action.VIEW", "-d", url]
        else:
            cmd = [opener, url]
        try:
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True
        except OSError:
            continue
    return False


def visible_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def center_ansi(s: str, width: int) -> str:
    vlen = visible_len(s)
    if vlen >= width:
        return s
    left = (width - vlen) // 2
    right = width - vlen - left
    return (" " * left) + s + (" " * right)


def get_term_size():
    try:
        sz = shutil.get_terminal_size((100, 32))
        return max(42, sz.columns), max(16, sz.lines)
    except OSError:
        return 100, 32


def make_tree_bg(cols, rows, scroll_f):
    bg_fg = np.zeros((rows, cols, 3), dtype=np.uint8)
    bg_chars = [[" " for _ in range(cols)] for _ in range(rows)]
    offset = int(scroll_f * 2.4)
    for r in range(rows):
        entry = TREE_LINES[(r + offset) % len(TREE_LINES)]
        guide_shift = (r + offset) % 3
        prefix = ("│   " * (1 + guide_shift)) if (r % 5 != 0) else ""
        line = prefix + entry
        wave = 0.72 + 0.28 * math.sin(scroll_f * 1.4 + r * 0.42)
        scan_flash = 1.25 if ((r + int(scroll_f * 3.2)) % 18 == 0) else 1.0
        for c in range(cols):
            ch = line[c] if c < len(line) else " "
            if ch != " ":
                bg_chars[r][c] = ch
                is_branch = ch in ("│", "├", "└", "─")
                red = int(min(255, (145 if is_branch else 225) * wave * scan_flash))
                green = int(min(55, (18 if is_branch else 34) * wave * scan_flash))
                blue = int(min(45, (16 if is_branch else 28) * wave * scan_flash))
                bg_fg[r, c] = (red, green, blue)
    return bg_chars, bg_fg


def apply_eye_glitch(top_rgb, bot_rgb, t, glitch_amt, seed):
    if glitch_amt <= 0.01:
        return top_rgb, bot_rgb

    rng = random.Random(seed)
    h_half, w, _ = top_rgb.shape
    t_out = top_rgb.copy()
    b_out = bot_rgb.copy()

    band_count = max(2, int(2 + glitch_amt * 5))
    for _ in range(band_count):
        y0 = rng.randrange(0, max(1, h_half))
        band_h = rng.randint(1, max(1, min(3, h_half // 4)))
        shift = int(rng.choice([-1, 1]) * rng.uniform(2, max(3, w * 0.18)) * glitch_amt)
        y1 = min(h_half, y0 + band_h)

        t_slice = np.roll(t_out[y0:y1], shift, axis=1)
        b_slice = np.roll(b_out[y0:y1], shift, axis=1)

        ch_shift = max(1, int(2 * glitch_amt))
        t_slice[:, :, 0] = np.roll(t_slice[:, :, 0], ch_shift, axis=1)
        t_slice[:, :, 2] = np.roll(t_slice[:, :, 2], -ch_shift, axis=1)
        b_slice[:, :, 0] = np.roll(b_slice[:, :, 0], ch_shift, axis=1)
        b_slice[:, :, 2] = np.roll(b_slice[:, :, 2], -ch_shift, axis=1)

        flash = 1.0 + 0.35 * glitch_amt * math.sin(t * 73.0 + y0)
        t_out[y0:y1] = np.clip(t_slice.astype(np.float32) * flash, 0, 255).astype(np.uint8)
        b_out[y0:y1] = np.clip(b_slice.astype(np.float32) * flash, 0, 255).astype(np.uint8)

    return t_out, b_out


def render_eye_box(
    box_w, box_h_rows, t, blink_amt, surprise_amt, glow,
    look_x, look_y, shake_x, shake_y, pupil_spring, glitch_amt=0.0, glitch_seed=0, ultra_ssaa=True
):
    base_h = max(12, box_h_rows * 2)
    base_w = max(24, box_w)

    sub = 2 if ultra_ssaa else 1
    h = base_h * sub
    w = base_w * sub

    y = np.linspace(-1.0, 1.0, h)[:, None]
    x = np.linspace(-1.0, 1.0, w)[None, :]
    aspect = (base_w / max(1.0, float(base_h))) * 0.90

    openness = max(0.012, min(1.26, 1.0 - blink_amt + surprise_amt * 0.22))
    env = np.clip(1.0 - (np.abs(x) ** 1.95), 0.0, 1.0)
    upper_lid = (-0.05 - 0.88 * (env ** 0.65)) * openness - surprise_amt * 0.06
    lower_lid = (0.07 + 0.66 * (env ** 0.76)) * openness + surprise_amt * 0.04

    yc = y - shake_y * 0.02
    xc = x + shake_x * 0.012

    # Eyelid skin/socket surround + smooth anti-aliased opening
    top_open = np.clip((yc - upper_lid) * 48.0, 0.0, 1.0)
    bot_open = np.clip((lower_lid - yc) * 48.0, 0.0, 1.0)
    side_open = np.clip((0.992 - np.abs(xc)) * 52.0, 0.0, 1.0)
    eye_mask = top_open * bot_open * side_open

    lid_fold_up = np.exp(-(((yc - (upper_lid - 0.11)) * 11.0) ** 2)) * (env ** 1.1)
    lid_fold_dn = np.exp(-(((yc - (lower_lid + 0.08)) * 15.0) ** 2)) * (env ** 1.2)
    socket_shade = np.clip(1.0 - (xc * xc * 0.55 + yc * yc * 0.45), 0.15, 1.0)

    lid_r = np.clip((36.0 + lid_fold_up * 26.0 + lid_fold_dn * 18.0) * socket_shade, 0, 255)
    lid_g = np.clip((10.0 + lid_fold_up * 8.0 + lid_fold_dn * 6.0) * socket_shade, 0, 255)
    lid_b = np.clip((12.0 + lid_fold_up * 10.0 + lid_fold_dn * 8.0) * socket_shade, 0, 255)
    lid_rgb = np.stack([lid_r, lid_g, lid_b], axis=-1)

    # Corneal dome refraction & iris geometry
    dx = (xc - look_x) * aspect
    dy = (yc - look_y) * 1.04
    r_raw = np.sqrt(dx * dx + dy * dy)
    dome_bulge = np.clip(1.0 - (r_raw * 0.72) ** 2, 0.0, 1.0)
    r = r_raw * (1.0 - 0.08 * dome_bulge)
    theta = np.arctan2(dy, dx)

    iris_r = 0.435 + surprise_amt * 0.018
    pupil_r = 0.138 + 0.012 * math.sin(t * 2.1) + pupil_spring * 0.095

    # Multi-scale iris fibers, crypts & limbal ring
    f1 = 0.5 + 0.5 * np.cos(theta * 112.0 + np.sin(r * 28.0) * 1.25)
    f2 = 0.5 + 0.5 * np.cos(theta * 56.0 - r * 19.0 + 0.35 * math.sin(t * 0.55))
    f3 = 0.5 + 0.5 * np.cos(theta * 24.0 + r * 11.0 - 0.2 * math.cos(t * 0.4))
    radial_waves = 0.76 + 0.24 * np.cos(r * 62.0)

    collarette = np.exp(-(((r - iris_r * 0.50) * 42.0) ** 2)) * 0.42
    limbal_ring = np.exp(-(((r - (iris_r - 0.020)) * 64.0) ** 2)) * 0.95
    pupil_collar = np.exp(-(((r - (pupil_r + 0.022)) * 78.0) ** 2)) * 0.55

    iris_falloff = np.clip(1.26 - 0.58 * (r / max(0.01, iris_r)), 0.28, 1.28)
    iris_lum = (f1 * 0.46 + f2 * 0.34 + f3 * 0.20) * radial_waves * iris_falloff + collarette + limbal_ring + pupil_collar

    # Sclera 3D shading + branching vessels + inner caruncle
    sphere = np.clip(1.14 - ((xc * aspect * 0.62) ** 2 + (yc * 0.92) ** 2) * 0.38, 0.38, 1.16)
    upper_lid_ao = 1.0 - 0.54 * np.exp(-(((yc - upper_lid) * 7.8) ** 2))
    lower_bounce = 0.10 * np.exp(-(((yc - (lower_lid - 0.07)) * 14.0) ** 2))

    v1 = np.exp(-((np.sin(theta * 13.0 + yc * 10.5 + 0.2 * np.cos(xc * 6.0)) * 15.0) ** 2))
    v2 = np.exp(-((np.cos(theta * 27.0 - xc * 14.0 + yc * 7.0) * 19.0) ** 2))
    vein_gate = np.clip((r_raw - iris_r * 0.96) * 2.5, 0.0, 1.0)
    veins = (v1 * 0.68 + v2 * 0.32) * vein_gate

    caruncle = np.exp(-(((xc + 0.91) ** 2) * 58.0 + ((yc - 0.02) ** 2) * 72.0)) * 0.55
    sclera_lum = (0.76 * sphere * upper_lid_ao + lower_bounce + caruncle * 0.25) - veins * 0.14

    iris_mask = np.clip((iris_r - r) * 76.0, 0.0, 1.0)
    pupil_mask = np.clip((r - pupil_r) * 84.0, 0.0, 1.0)
    pupil_ao = 1.0 - 0.45 * np.exp(-(((r - pupil_r) * 34.0) ** 2))

    scl_r = np.clip(sclera_lum * 234.0 + veins * 62.0, 0, 255)
    scl_g = np.clip(sclera_lum * 204.0 - veins * 108.0, 0, 255)
    scl_b = np.clip(sclera_lum * 202.0 - veins * 116.0, 0, 255)

    ir_v = np.clip(iris_lum * glow * 0.86, 0.0, 1.38)
    ir_r = np.clip((ir_v ** 0.86) * 246.0, 0, 255)
    ir_g = np.clip((ir_v ** 2.30) * 82.0, 0, 255)
    ir_b = np.clip((ir_v ** 3.05) * 44.0, 0, 255)

    eyeball_rgb = np.stack([scl_r, scl_g, scl_b], axis=-1) * (1.0 - iris_mask[..., None]) + (
        np.stack([ir_r, ir_g, ir_b], axis=-1) * (iris_mask * pupil_ao)[..., None]
    )
    eyeball_rgb = eyeball_rgb * (0.025 + 0.975 * pupil_mask[..., None])

    # Wet tear-film catchlights & lash-line occlusion
    c1x = look_x - 0.115 / max(0.65, aspect)
    c1y = look_y - 0.135
    catch_main = np.exp(-((((xc - c1x) * aspect) ** 2) * 280.0 + ((yc - c1y) ** 2) * 280.0))

    c2x = look_x + 0.105 / max(0.65, aspect)
    c2y = look_y + 0.095
    catch_sub = np.exp(-((((xc - c2x) * aspect) ** 2) * 460.0 + ((yc - c2y) ** 2) * 460.0)) * 0.58

    tear_rim = np.exp(-(((yc - (lower_lid - 0.016)) * 84.0) ** 2)) * (env ** 1.45) * 0.52
    lash_line = np.exp(-(((yc - (upper_lid + 0.014)) * 90.0) ** 2)) * (env ** 1.25) * 0.65

    yy, xx = np.mgrid[0:h, 0:w]
    dither = BAYER_4X4[(yy // sub) % 4, (xx // sub) % 4] * (0.006 if ultra_ssaa else 0.025)

    spec_val = np.clip((catch_main + catch_sub + tear_rim) * 255.0 * eye_mask, 0, 255)[..., None]
    eyeball_rgb = np.clip(eyeball_rgb * (1.0 - lash_line[..., None] * 0.45) + spec_val * 0.94 + dither * 10.0, 0, 255)

    rgb = lid_rgb * (1.0 - eye_mask[..., None]) + eyeball_rgb * eye_mask[..., None]

    if sub > 1:
        rgb = rgb.reshape(base_h, sub, base_w, sub, 3).mean(axis=(1, 3))

    rgb_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
    top_rgb, bot_rgb = rgb_u8[0::2], rgb_u8[1::2]
    return apply_eye_glitch(top_rgb, bot_rgb, t, glitch_amt, glitch_seed)


def play_boot_intro(audio):
    audio.play_boot()
    steps = 24
    labels = [
        (f"{BRAND_NAME} // CYBER PULSE", "Mounting tree stream..."),
        (f"{BRAND_NAME} // AUDIO CORE", "Calibrating horror score..."),
        (f"{BRAND_NAME} // WATCHER", f"Syncing reflex // {DEV_NAME}"),
    ]
    for p in range(1, steps + 1):
        frac = p / float(steps)
        stage_idx = min(2, int(frac * 3.0))
        cmd, subtitle = labels[stage_idx]
        cols, rows = get_term_size()
        box_w = max(28, min(cols - 6, 48))
        top_y = max(1, (rows - 5) // 2)
        bar_w = max(12, box_w - 14)
        filled = int(frac * bar_w)
        bar = "█" * filled + "░" * (bar_w - filled)
        pct = int(frac * 100)

        bg_chars, bg_fg = make_tree_bg(cols, rows, p * 0.25)
        out = ["\x1b[H"]
        for r in range(rows):
            if r == top_y:
                inner = f"╔{'═' * (box_w - 2)}╗"
                out.append(center_ansi(f"\x1b[1;91m{inner}{RESET}", cols) + "\n")
            elif r == top_y + 1:
                txt = f"║{cmd.center(box_w - 2)}║"
                out.append(center_ansi(f"\x1b[1;97;41m{txt}{RESET}", cols) + "\n")
            elif r == top_y + 2:
                txt = f"║{subtitle.center(box_w - 2)}║"
                out.append(center_ansi(f"\x1b[91m{txt}{RESET}", cols) + "\n")
            elif r == top_y + 3:
                prog = f"[{bar}] {pct:3d}%"
                txt = f"║{prog.center(box_w - 2)}║"
                out.append(center_ansi(f"\x1b[1;91m{txt}{RESET}", cols) + "\n")
            elif r == top_y + 4:
                inner = f"╚{'═' * (box_w - 2)}╝"
                out.append(center_ansi(f"\x1b[1;91m{inner}{RESET}", cols) + "\n")
            else:
                row_buf = []
                prev = None
                for c in range(cols):
                    fg = tuple(bg_fg[r, c])
                    if fg != prev:
                        row_buf.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                        prev = fg
                    row_buf.append(bg_chars[r][c])
                row_buf.append(RESET + "\n")
                out.append("".join(row_buf))
        sys.stdout.write("".join(out))
        sys.stdout.flush()
        time.sleep(0.145)


def play_hacking_dialog(audio):
    audio.play_breach()
    lines = [
        ("ROOT BREACH DETECTED", "\x1b[1;97;41m"),
        ("Target: LOCAL_TERMUX_SHELL", "\x1b[1;91m"),
        (f"Injecting: {BRAND_NAME}.Watcher.Hook", "\x1b[91m"),
        ("Bypassing sandbox telemetry... OK", "\x1b[91m"),
        (f"Optic feed hijacked by {BRAND_NAME}", "\x1b[1;97m"),
        ("WARNING: YOU ARE BEING WATCHED", "\x1b[1;91m"),
    ]
    total_frames = 26
    for f in range(total_frames):
        cols, rows = get_term_size()
        box_w = max(34, min(cols - 6, 56))
        box_h = len(lines) + 4
        top_y = max(1, (rows - box_h) // 2)
        bg_chars, bg_fg = make_tree_bg(cols, rows, 30.0 + f * 0.55)

        visible_count = min(len(lines), 1 + (f * len(lines)) // 14)
        flash = (f % 4 == 0 and f < 16)
        border_col = "\x1b[1;97m" if flash else "\x1b[1;91m"

        out = ["\x1b[H"]
        for r in range(rows):
            if r == top_y:
                title = " ! SYSTEM COMPROMISED ! "
                inner = title.center(box_w - 2, "═")
                out.append(center_ansi(f"{border_col}╔{inner}╗{RESET}", cols) + "\n")
            elif top_y < r < top_y + box_h - 1:
                idx = r - (top_y + 1)
                if idx < len(lines):
                    msg, col = lines[idx]
                    if idx < visible_count:
                        chars_show = len(msg) if idx < visible_count - 1 else max(1, int(len(msg) * min(1.0, ((f % 4) + 1) / 4.0)))
                        typed = msg[:chars_show]
                        if idx == visible_count - 1 and f < total_frames - 2:
                            typed += "█"
                    else:
                        typed = ""
                    out.append(center_ansi(f"{border_col}║{RESET}{col} {typed.ljust(box_w - 4)} {RESET}{border_col}║{RESET}", cols) + "\n")
                else:
                    hex_line = f"0x{random.randint(0x1000, 0xFFFF):04X} :: PAYLOAD_LOCKED"
                    out.append(center_ansi(f"{border_col}║{RESET}\x1b[91m {hex_line.center(box_w - 4)} {RESET}{border_col}║{RESET}", cols) + "\n")
            elif r == top_y + box_h - 1:
                inner = "═" * (box_w - 2)
                out.append(center_ansi(f"{border_col}╚{inner}╝{RESET}", cols) + "\n")
            else:
                row_buf = []
                prev = None
                for c in range(cols):
                    fg = tuple(bg_fg[r, c])
                    if fg != prev:
                        row_buf.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                        prev = fg
                    row_buf.append(bg_chars[r][c])
                row_buf.append(RESET + "\n")
                out.append("".join(row_buf))
        sys.stdout.write("".join(out))
        sys.stdout.flush()
        time.sleep(0.085)


def clear_session_artifacts():
    removed = []
    for path in (
        CYBER_BOOT_WAV,
        BREACH_WAV,
        HORROR_SCORE_WAV,
        GLITCH_WAV,
        SURPRISE_WAV,
        JACKAL_HOWL_WAV,
        MONKEY_CHATTER_WAV,
        GHOST_LAUGH_WAV,
        CREEPY_VOICE_WAV,
    ):
        try:
            if os.path.exists(path):
                os.remove(path)
                removed.append(os.path.basename(path))
        except OSError:
            pass
    try:
        if os.path.isdir(AUDIO_DIR) and not os.listdir(AUDIO_DIR):
            os.rmdir(AUDIO_DIR)
    except OSError:
        pass
    return len(removed)


def exit_and_indicate_profile(session_cleared=False, countdown_sec=2.0):
    cols, rows = get_term_size()
    w = max(44, min(cols - 4, 70))
    inner_w = w - 2
    launched = False
    triggered = False
    start = time.monotonic()

    while True:
        elapsed = time.monotonic() - start
        rem = max(0.0, countdown_sec - elapsed)
        if not triggered and rem <= 0.0:
            launched = open_developer_profile(DEV_CONTACT)
            triggered = True

        status_line = (
            f"Session: {'CLEARED' if session_cleared else 'CLOSED'} | "
            f"{'FB PROFILE OPENED' if triggered and launched else ('FB MANUAL LINK' if triggered else f'INDICATING FB IN {rem:.1f}s')}"
        )
        bar_w = max(12, inner_w - 20)
        frac = min(1.0, elapsed / max(0.1, countdown_sec))
        bar = "█" * int(frac * bar_w) + "░" * (bar_w - int(frac * bar_w))

        card = [
            f"╔{'═' * inner_w}╗",
            f"║{f'{BRAND_NAME} // EXIT & FACEBOOK INDICATE'.center(inner_w)}║",
            f"╠{'═' * inner_w}╣",
            f"║{f'Welcome & Thank You for using {BRAND_NAME} Eye!'.center(inner_w)}║",
            f"║{f'Developer: {DEV_NAME}'.center(inner_w)}║",
            f"║{status_line.center(inner_w)}║",
            f"║{f'[{bar}] {int(frac * 100):3d}%'.center(inner_w)}║",
            f"╠{'─' * inner_w}╣",
            f"║{'Invite: Run again anytime -> python eye_tui.py'.center(inner_w)}║",
            f"║{f'Profile: {DEV_CONTACT}'.center(inner_w)}║",
            f"╚{'═' * inner_w}╝",
        ]
        out = ["\x1b[2J\x1b[H\n"]
        for idx, line in enumerate(card):
            if idx == 1:
                style = "\x1b[1;97;41m"
            elif idx in (0, 2, 7, len(card) - 1):
                style = "\x1b[1;91m"
            else:
                style = "\x1b[91m"
            out.append(center_ansi(f"{style}{line}{RESET}", cols) + "\n")
        sys.stdout.write("".join(out))
        sys.stdout.flush()

        if triggered:
            break
        time.sleep(0.08)


def compute_box_geometry(cols, rows, box_scale):
    body_rows = max(12, rows - 2)
    target_w = 50 if box_scale < 0.92 else min(cols - 4, 72)
    target_h = 15 if box_scale < 0.92 else min(body_rows - 4, 22)
    box_w = max(30, min(cols - 4, target_w))
    box_h = max(9, min(body_rows - 4, target_h))
    box_left = max(0, (cols - (box_w + 2)) // 2)
    box_top = max(0, (body_rows - (box_h + 2)) // 2)
    return body_rows, box_w, box_h, box_left, box_top


def main():
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    audio = CreepyAudioEngine()
    sys.stdout.write(ALT_ON + HIDE_CURSOR)
    sys.stdout.flush()

    play_boot_intro(audio)
    play_hacking_dialog(audio)
    audio.start_drone()
    audio.start_voice_loop()

    t = 0.0
    speed = 1.0
    glow = 1.22
    box_scale = 1.0
    ultra_ssaa = True
    paused = False
    clear_session_on_exit = False

    target_lx, target_ly = 0.0, 0.0
    cur_lx, cur_ly = 0.0, 0.0
    next_saccade = 1.2

    pupil_spring = 0.0
    pupil_vel = 0.0

    blink_timer = 0.0
    next_blink = 2.6
    surprise_timer = 0.0
    next_surprise = 5.5

    glitch_timer = 0.0
    glitch_duration = 0.22
    next_glitch = random.uniform(2.8, 6.2)

    next_jackal = random.uniform(5.0, 9.5)
    next_monkey = random.uniform(6.5, 11.5)
    next_laugh = random.uniform(8.0, 14.0)
    glitch_seed = 1

    last_time = time.monotonic()
    fps = 12.0

    try:
        tty.setcbreak(fd)
        while True:
            now = time.monotonic()
            dt = max(0.001, min(0.1, now - last_time))
            last_time = now
            fps = 0.88 * fps + 0.12 * (1.0 / dt)

            if select.select([sys.stdin], [], [], 0)[0]:
                ch = sys.stdin.read(1).lower()
                if ch == "e":
                    clear_session_on_exit = True
                    break
                elif ch == "q":
                    break
                elif ch == " ":
                    blink_timer = 0.34
                elif ch == "s":
                    surprise_timer = 1.25
                    target_lx, target_ly = 0.0, -0.04
                    audio.play_surprise()
                elif ch == "t":
                    glitch_duration = 0.28
                    glitch_timer = glitch_duration
                    glitch_seed = random.randint(1, 999999)
                    audio.play_glitch()
                elif ch == "m":
                    audio.toggle_mute()
                elif ch == "b":
                    box_scale = 0.78 if box_scale > 0.92 else 1.0
                elif ch == "h":
                    ultra_ssaa = not ultra_ssaa
                elif ch in ("+", "="):
                    speed = min(3.0, round(speed + 0.25, 2))
                elif ch in ("-", "_"):
                    speed = max(0.25, round(speed - 0.25, 2))
                elif ch == "g":
                    glow = 0.85 if glow > 1.45 else round(glow + 0.2, 2)
                elif ch == "p":
                    paused = not paused

            if not paused:
                t += dt * speed
                next_blink -= dt * speed
                next_surprise -= dt * speed
                next_saccade -= dt * speed
                next_glitch -= dt * speed
                next_jackal -= dt * speed
                next_monkey -= dt * speed
                next_laugh -= dt * speed

                if next_saccade <= 0:
                    target_lx = random.uniform(-0.22, 0.22)
                    target_ly = random.uniform(-0.12, 0.12)
                    next_saccade = random.uniform(0.9, 2.4)

                blend = 1.0 - math.exp(-dt * speed * 14.0)
                cur_lx += (target_lx - cur_lx) * blend
                cur_ly += (target_ly - cur_ly) * blend

                if next_blink <= 0:
                    blink_timer = 0.34
                    next_blink = random.uniform(2.2, 4.4)
                if next_surprise <= 0:
                    surprise_timer = 1.2
                    next_surprise = random.uniform(5.5, 9.5)
                    audio.play_surprise()
                if next_glitch <= 0:
                    glitch_duration = random.uniform(0.14, 0.32)
                    glitch_timer = glitch_duration
                    glitch_seed = random.randint(1, 999999)
                    next_glitch = random.uniform(2.6, 6.0)
                    audio.play_glitch()
                if next_jackal <= 0:
                    audio.play_jackal_howl()
                    next_jackal = random.uniform(8.5, 15.0)
                if next_monkey <= 0:
                    audio.play_monkey_chatter()
                    next_monkey = random.uniform(10.0, 17.5)
                if next_laugh <= 0:
                    audio.play_ghost_laugh()
                    next_laugh = random.uniform(12.0, 21.0)

            blink_amt = 0.0
            if blink_timer > 0:
                blink_timer = max(0.0, blink_timer - dt)
                blink_amt = math.sin((1.0 - blink_timer / 0.34) * math.pi)

            surprise_amt = 0.0
            shake_x = 0.0
            shake_y = 0.0
            if surprise_timer > 0:
                surprise_timer = max(0.0, surprise_timer - dt)
                env = math.sin((surprise_timer / 1.2) * math.pi)
                surprise_amt = env
                shake_x = math.sin(t * 48.0) * env * 0.55
                shake_y = math.cos(t * 41.0) * env * 0.35

            glitch_amt = 0.0
            if glitch_timer > 0:
                glitch_timer = max(0.0, glitch_timer - dt)
                glitch_amt = math.sin((glitch_timer / max(0.01, glitch_duration)) * math.pi)
                shake_x += math.sin(t * 95.0) * glitch_amt * 0.45
                if random.random() < 0.45:
                    glitch_seed = random.randint(1, 999999)

            target_pupil = surprise_amt
            force = (target_pupil - pupil_spring) * 68.0 - pupil_vel * 11.0
            pupil_vel += force * dt
            pupil_spring = max(0.0, min(1.2, pupil_spring + pupil_vel * dt))

            cols, rows = get_term_size()
            body_rows, box_w, box_h, box_left, box_top = compute_box_geometry(cols, rows, box_scale)

            bg_chars, bg_fg = make_tree_bg(cols, body_rows, t * 2.7)
            top_rgb, bot_rgb = render_eye_box(
                box_w, box_h, t, blink_amt, surprise_amt, glow,
                cur_lx, cur_ly, shake_x, shake_y, pupil_spring,
                glitch_amt=glitch_amt, glitch_seed=glitch_seed, ultra_ssaa=ultra_ssaa
            )

            out = ["\x1b[H"]

            snd_tag = "OFF" if not audio.enabled else ("MUTE" if audio.muted else "SND")
            mode = (
                "PAUSED" if paused
                else ("GLITCH" if glitch_amt > 0.25 else ("SURPRISED" if surprise_amt > 0.25 else "ACTIVE"))
            )
            top_hud = f" {BRAND_NAME} // WATCHER  |  FPS:{fps:4.1f}  |  {mode}  |  {snd_tag}  |  EXIT->FB "
            out.append(f"\x1b[1;97;41m{top_hud[:cols].ljust(cols)}{RESET}\n")

            for r in range(body_rows):
                row_buf = []
                in_box_v = (box_top <= r < box_top + box_h + 2)
                if not in_box_v:
                    prev = None
                    for c in range(cols):
                        fg = tuple(bg_fg[r, c])
                        if fg != prev:
                            row_buf.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                            prev = fg
                        row_buf.append(bg_chars[r][c])
                    row_buf.append(RESET)
                else:
                    prev = None
                    for c in range(box_left):
                        fg = tuple(bg_fg[r, c])
                        if fg != prev:
                            row_buf.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                            prev = fg
                        row_buf.append(bg_chars[r][c])
                    row_buf.append(RESET)

                    if r == box_top:
                        title = " CODEXBD EYE "
                        inner = list("═" * box_w)
                        mid = max(0, (box_w - len(title)) // 2)
                        for i, ch in enumerate(title):
                            if mid + i < box_w:
                                inner[mid + i] = ch
                        row_buf.append(f"\x1b[1;91m╔{''.join(inner)}╗{RESET}")
                    elif r == box_top + box_h + 1:
                        row_buf.append(f"\x1b[1;91m╚{'═' * box_w}╝{RESET}")
                    else:
                        er = r - (box_top + 1)
                        row_buf.append("\x1b[1;91m║\x1b[0m")
                        prev_pair = None
                        for c in range(box_w):
                            tr, tg, tb = top_rgb[er, c]
                            br, bg_, bb = bot_rgb[er, c]
                            pair = (int(tr), int(tg), int(tb), int(br), int(bg_), int(bb))
                            if pair != prev_pair:
                                row_buf.append(
                                    f"\x1b[38;2;{pair[0]};{pair[1]};{pair[2]};48;2;{pair[3]};{pair[4]};{pair[5]}m"
                                )
                                prev_pair = pair
                            row_buf.append("▀")
                        row_buf.append(f"{RESET}\x1b[1;91m║{RESET}")

                    right_start = box_left + box_w + 2
                    prev = None
                    for c in range(right_start, cols):
                        fg = tuple(bg_fg[r, c])
                        if fg != prev:
                            row_buf.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                            prev = fg
                        row_buf.append(bg_chars[r][c])
                    row_buf.append(RESET)
                out.append("".join(row_buf) + "\n")

            bot_hud = (
                f" {BRAND_NAME} · {DEV_NAME}  [E]CLEAR+EXIT  [Q]QUIT  [M]MUTE "
            )
            out.append(f"\x1b[1;31;40m{bot_hud[:cols].ljust(cols)}{RESET}")

            sys.stdout.write("".join(out))
            sys.stdout.flush()
            time.sleep(0.025)
    finally:
        audio.close()
        removed_count = clear_session_artifacts() if clear_session_on_exit else 0
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        sys.stdout.write(SHOW_CURSOR + ALT_OFF + RESET)
        exit_and_indicate_profile(
            session_cleared=(clear_session_on_exit or removed_count > 0),
            countdown_sec=2.0,
        )


if __name__ == "__main__":
    main()
