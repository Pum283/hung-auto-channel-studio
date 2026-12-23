"""Tự sinh nhạc nền ambient cho video ngang, chỉ bằng numpy (không mẫu âm, không thư viện nhạc, không tải gì).

Nguồn gốc: toàn bộ âm thanh tạo từ công thức trong tệp này (sóng sin cộng hòa âm, nhiễu lọc, vang tự tạo).
Không dùng bản ghi, sample hay giai điệu của ai. Tạo ngày 23/12/2026 cho kênh video ngang
(thay assets/bgm/ambient_studio.wav không rõ nguồn gốc). Giữ tệp này làm bằng chứng nguồn gốc.

Chất nhạc giống mẫu cũ: nền (pad) chậm, êm, không trống, cao độ quanh C3–G4.
- 8 hợp âm họ La thứ / Đô trưởng, mỗi hợp âm 13 s, chuyển dần trong 5 s.
- Bè trầm rất nhỏ, vài tiếng chuông mềm thưa, một lớp "hơi gió" (nhiễu lọc) rất nhỏ, vang dài.

Nối vòng không nghe vết: mọi tần số là bội số nguyên của 1/T (T = độ dài bài), đường bao tuần hoàn theo T,
tiếng chuông và đuôi vang gói vòng về đầu bài. Tín hiệu tuần hoàn đúng theo T, nên phát lặp
(ffmpeg -stream_loop) không có chỗ nối.
Âm lượng: chỉnh theo độ to K-weighted (BS.1770, không cổng) cho bằng tệp tham chiếu nếu có, còn không thì −20,3 LUFS.

Chạy (từ thư mục dự án):
  .venv/Scripts/python.exe scripts/sinh_nhac_nen_ambient.py [--out assets/bgm/ambient_long_gen_v1.wav]
         [--ref assets/bgm/ambient_studio.wav] [--seed 2312] [--sec 104]
Cùng seed và cùng bản numpy thì ra đúng từng mẫu (md5 in cuối lệnh).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import wave
from pathlib import Path

import numpy as np

SR = 22050                      # như bản cũ: nội dung chủ yếu < 2 kHz, tệp nhỏ (mono 16-bit)
A4 = 440.0
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name: str) -> float:
    """'A3' → 220.0"""
    p, octv = name[:-1], int(name[-1])
    return A4 * 2 ** ((NOTE[p] + 12 * (octv + 1) - 69) / 12)


# Hợp âm (bè trầm, các nốt pad) — quanh C3–G4 như mẫu cũ, lần lượt rồi quay về đầu.
CHORDS = [
    ("A2", ["C3", "E3", "G3", "B3", "E4"]),     # Am9
    ("F2", ["A2", "C3", "E3", "G3", "C4"]),     # Fmaj7(9)
    ("C3", ["E3", "G3", "B3", "D4", "G4"]),     # Cmaj9
    ("G2", ["B2", "D3", "A3", "C4", "E4"]),     # G6sus/add9
    ("A2", ["C3", "E3", "A3", "C4", "G4"]),     # Am7
    ("F2", ["A2", "C3", "F3", "A3", "E4"]),     # Fmaj7
    ("E2", ["G3", "B3", "D4", "E4"]),           # Em7
    ("G2", ["B2", "D3", "G3", "A3", "D4"]),     # G(add9)
]
BELL_SCALE = ["A4", "C5", "D5", "E5", "G5", "A5"]   # ngũ cung La thứ, chỉ điểm xuyết


class Tone:
    """Tần số lượng tử theo 1/T để cả bài tuần hoàn đúng theo T."""

    def __init__(self, n: int):
        self.n = n
        self.T = n / SR
        self.t = np.arange(n) / SR

    def q(self, f: float) -> float:
        return round(f * self.T) / self.T

    def sin(self, f: float, phase: float = 0.0) -> np.ndarray:
        return np.sin(2 * np.pi * self.q(f) * self.t + phase)


def circ_window(n: int, center: float, half: float, fade: float) -> np.ndarray:
    """Đường bao trên vòng tròn (mẫu): =1 trong ±(half - fade/2) quanh center, chuyển cos² dài `fade`."""
    idx = np.arange(n)
    d = np.abs(((idx - center + n / 2) % n) - n / 2)          # khoảng cách vòng
    a, b = half - fade / 2, half + fade / 2
    w = np.clip((b - d) / (b - a), 0, 1)
    return np.sin(w * np.pi / 2) ** 2


def periodic_lfo(tn: Tone, cycles: int, depth: float, phase: float) -> np.ndarray:
    return 1 - depth + depth * 0.5 * (1 + np.cos(2 * np.pi * cycles * tn.t / tn.T + phase))


def spectral_lowpass(x: np.ndarray, fc: float, slope_oct_db: float = 12.0) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.where(f <= fc, 1.0, 10 ** (-slope_oct_db * np.log2(np.maximum(f, 1e-9) / fc) / 20))
    return np.fft.irfft(X * g, len(x))


def k_weight_power(x: np.ndarray, sr: int) -> float:
    """Công suất sau lọc K (BS.1770: kệ cao +4 dB ~1,7 kHz + lọc thông cao ~38 Hz), tính qua phổ (không cổng)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    z = np.exp(-2j * np.pi * f / sr)

    def biquad(b, a):
        return (b[0] + b[1] * z + b[2] * z ** 2) / (a[0] + a[1] * z + a[2] * z ** 2)

    # hệ số BS.1770 tính lại cho sr bất kỳ (theo pyloudnorm / libebur128)
    import math
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = math.tan(math.pi * f0 / sr)
    Vh = 10 ** (G / 20)
    Vb = Vh ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    shelf = biquad([(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0],
                   [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = math.tan(math.pi * f0 / sr)
    hp = biquad([1, -2, 1], [1, 2 * (K * K - 1) / (1 + K / Q + K * K), (1 - K / Q + K * K) / (1 + K / Q + K * K)])
    P = np.abs(X * shelf * hp) ** 2
    P[1:-1] *= 2
    return float(P.sum() / len(x) ** 2)


def lufs(x: np.ndarray, sr: int) -> float:
    return -0.691 + 10 * np.log10(k_weight_power(x, sr) + 1e-20)


def read_wav_mono(p: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(p)) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        assert w.getsampwidth() == 2, "chỉ đọc wav 16-bit"
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64).reshape(-1, ch).mean(1) / 32768
    return x, sr


def synth(sec: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(round(sec * SR))
    tn = Tone(n)
    out = np.zeros(n)
    seg = n / len(CHORDS)
    fade = 5.0 * SR
    # ---- pad + bè trầm
    for k, (bass, notes) in enumerate(CHORDS):
        env = circ_window(n, (k + 0.5) * seg, seg / 2, fade)
        layer = np.zeros(n)
        for j, nm in enumerate(notes):
            f = hz(nm)
            for det in (-0.11, 0.0, 0.13):                     # 3 giọng lệch nhẹ → dày, chậm "thở"
                ph = rng.uniform(0, 2 * np.pi)
                for h, amp in ((1, 1.0), (2, 0.22), (3, 0.07), (4, 0.025)):
                    if f * h > 2400:
                        break
                    layer += amp * tn.sin(f * h + det * h, ph * h)
            layer *= 1.0
        lfo = periodic_lfo(tn, 3 + k % 4, 0.18, rng.uniform(0, 2 * np.pi))
        out += env * lfo * layer / (3 * len(notes)) * 0.9
        b = hz(bass)
        out += env * (0.55 * tn.sin(b) + 0.12 * tn.sin(2 * b)) * 0.14
    # ---- chuông mềm, thưa (≈ 1 tiếng / 8 s), gói vòng
    bells = np.zeros(n)
    n_bells = int(sec / 8)
    starts = (np.arange(n_bells) * n / n_bells + rng.uniform(0.15, 0.85, n_bells) * n / n_bells).astype(int)
    for s in starts:
        nm = BELL_SCALE[rng.integers(len(BELL_SCALE))]
        f = tn.q(hz(nm))
        L = int(6.0 * SR)
        k = np.arange(L)
        e = (1 - np.exp(-k / (0.06 * SR))) * np.exp(-k / (1.6 * SR))
        idx = (s + k) % n
        tt = (s + k) / SR
        tone = np.sin(2 * np.pi * f * tt) + 0.18 * np.sin(2 * np.pi * tn.q(2 * f) * tt) + \
            0.05 * np.sin(2 * np.pi * tn.q(3.01 * f) * tt)
        np.add.at(bells, idx, e * tone * rng.uniform(0.7, 1.0))
    out += spectral_lowpass(bells, 1800) * 0.10
    # ---- hơi gió: nhiễu hồng lọc 150–1200 Hz, phồng chậm
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    shape = np.where((f > 150) & (f < 1200), 1 / np.sqrt(np.maximum(f, 1)), 0)
    air = np.fft.irfft(X * shape, n)
    air /= np.sqrt((air ** 2).mean())
    out += air * periodic_lfo(tn, 5, 0.85, rng.uniform(0, 2 * np.pi)) * 0.012
    # ---- vang: tích chập VÒNG với đáp ứng xung tự tạo (nhiễu tắt dần ~4,5 s, tối dần) → giữ tuần hoàn
    L = int(4.5 * SR)
    k = np.arange(L)
    ir = rng.standard_normal(L) * np.exp(-6.9 * k / L)
    ir = spectral_lowpass(np.pad(ir, (0, n - L)), 2500)[:L]
    ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    irp = np.zeros(n)
    irp[:L] = ir / np.sqrt((ir ** 2).sum())
    wet = np.fft.irfft(np.fft.rfft(out) * np.fft.rfft(irp), n)
    y = 0.72 * out + 0.55 * wet / (np.sqrt((wet ** 2).mean()) / np.sqrt((out ** 2).mean()) + 1e-12)
    return spectral_lowpass(y - y.mean(), 3000)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/bgm/ambient_long_gen_v1.wav")
    ap.add_argument("--ref", default="assets/bgm/ambient_studio.wav", help="tệp lấy mức âm lượng (chỉ đo, không dùng âm)")
    ap.add_argument("--target-lufs", type=float, default=None)
    ap.add_argument("--seed", type=int, default=2312)
    ap.add_argument("--sec", type=float, default=104.0)
    a = ap.parse_args()
    y = synth(a.sec, a.seed)
    if a.target_lufs is not None:
        target = a.target_lufs
    elif Path(a.ref).is_file():
        r, rsr = read_wav_mono(Path(a.ref))
        target = lufs(r, rsr)
    else:
        target = -20.3
    y *= 10 ** ((target - lufs(y, SR)) / 20)
    pk = np.abs(y).max()
    if pk > 0.5:                                             # trần đỉnh −6 dBFS (nền êm, không cần to)
        y *= 0.5 / pk
    pcm = np.round(np.clip(y, -1, 1) * 32767).astype("<i2")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    yy = pcm.astype(np.float64) / 32768
    info = {"out": str(out), "sec": round(len(pcm) / SR, 3), "sr": SR, "seed": a.seed, "numpy": np.__version__,
            "lufs_ungated": round(lufs(yy, SR), 2), "target_lufs": round(target, 2),
            "rms_dbfs": round(20 * np.log10(np.sqrt((yy ** 2).mean())), 2),
            "peak_dbfs": round(20 * np.log10(np.abs(yy).max()), 2),
            "seam_jump": round(float(abs(yy[0] - yy[-1])), 5),
            "md5": hashlib.md5(out.read_bytes()).hexdigest()}
    print(json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
