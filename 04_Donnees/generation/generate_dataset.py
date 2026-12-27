from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "processed" / "dataset_lumiguard.csv"
FS_HZ = 100
WINDOW_S = 1.0
N_SAMPLES = int(FS_HZ * WINDOW_S)
CLASSES = ["normal", "frappe", "effraction"]
N_SESSIONS = 20
WINDOWS_PER_CLASS_PER_SESSION = 60

IMPULSE_THRESH_VIB = 1.2
SOUND_THRESH = 0.35


def make_normal(rng, noise_scale, mic_gain):
    t = np.linspace(0.0, WINDOW_S, N_SAMPLES, endpoint=False)
    drift = rng.uniform(0.02, 0.12) * np.sin(2.0 * np.pi * rng.uniform(0.5, 2.5) * t + rng.uniform(0, 2 * np.pi))
    vib = drift + rng.normal(0.0, 0.18 * noise_scale, N_SAMPLES)
    son = np.abs(rng.normal(0.08 * mic_gain, 0.06 * mic_gain, N_SAMPLES))
    if rng.random() < 0.10:
        idx = rng.integers(10, N_SAMPLES - 10)
        amp = rng.uniform(0.9, 1.9)
        vib[idx:idx + 3] += amp * np.array([0.6, 1.0, 0.4])
        son[idx:idx + 4] += rng.uniform(0.15, 0.32) * mic_gain
    return vib, son


def make_frappe(rng, noise_scale, mic_gain):
    t = np.linspace(0.0, WINDOW_S, N_SAMPLES, endpoint=False)
    vib = rng.normal(0.0, 0.20 * noise_scale, N_SAMPLES)
    son = np.abs(rng.normal(0.09 * mic_gain, 0.06 * mic_gain, N_SAMPLES))
    n_knocks = int(rng.integers(2, 5))
    centers = np.sort(rng.choice(np.arange(10, N_SAMPLES - 10), size=n_knocks, replace=False))
    for c in centers:
        amp = rng.uniform(1.6, 3.8)
        decay = rng.uniform(0.02, 0.045)
        pulse = amp * np.exp(-np.maximum(t - t[c], 0.0) / decay) * (t >= t[c])
        osc = np.sin(2.0 * np.pi * rng.uniform(12.0, 22.0) * (t - t[c]))
        vib += pulse * np.abs(osc)
        son += rng.uniform(0.35, 0.78) * mic_gain * np.exp(-np.maximum(t - t[c], 0.0) / 0.05) * (t >= t[c])
    return vib, son


def make_effraction(rng, noise_scale, mic_gain):
    t = np.linspace(0.0, WINDOW_S, N_SAMPLES, endpoint=False)
    vib = rng.normal(0.0, 0.22 * noise_scale, N_SAMPLES)
    son = np.abs(rng.normal(0.10 * mic_gain, 0.07 * mic_gain, N_SAMPLES))
    if rng.random() < 0.5:
        c = int(rng.integers(15, N_SAMPLES - 25))
        amp = rng.uniform(4.8, 9.5)
        decay = rng.uniform(0.06, 0.14)
        env = np.exp(-np.maximum(t - t[c], 0.0) / decay) * (t >= t[c])
        vib += amp * env * np.cos(2.0 * np.pi * rng.uniform(8.0, 16.0) * (t - t[c]))
        son += rng.uniform(0.65, 1.15) * mic_gain * env
    else:
        start = int(rng.integers(5, 25))
        dur = int(rng.integers(45, 75))
        end = min(start + dur, N_SAMPLES)
        freq = rng.uniform(4.0, 10.0)
        amp = rng.uniform(2.2, 4.5)
        vib[start:end] += amp * np.sin(2.0 * np.pi * freq * t[start:end])
        son[start:end] += rng.uniform(0.30, 0.65) * mic_gain * (0.6 + 0.4 * np.abs(np.sin(2.0 * np.pi * freq * t[start:end])))
    return vib, son


def extract_features(vib, son):
    abs_vib = np.abs(vib)
    vib_rms = float(np.sqrt(np.mean(vib ** 2)))
    vib_peak = float(np.max(abs_vib))
    crest_factor = float(vib_peak / (vib_rms + 1e-6))
    above = abs_vib > IMPULSE_THRESH_VIB
    n_impulses = int(np.sum(above[1:] & (~above[:-1])) + (1 if above[0] else 0))
    sound_energy = float(np.mean(son ** 2))
    dur_above_thresh = float(np.sum(above) / FS_HZ)
    return {
        "vib_rms": round(vib_rms, 5),
        "vib_peak": round(vib_peak, 5),
        "crest_factor": round(crest_factor, 5),
        "n_impulses": n_impulses,
        "sound_energy": round(sound_energy, 5),
        "dur_above_thresh": round(dur_above_thresh, 5),
    }


def generate():
    rng = np.random.default_rng(SEED)
    session_ids = np.arange(N_SESSIONS)
    rng.shuffle(session_ids)
    split_map = {}
    for s in session_ids[:14]:
        split_map[int(s)] = "train"
    for s in session_ids[14:17]:
        split_map[int(s)] = "val"
    for s in session_ids[17:]:
        split_map[int(s)] = "test"

    rows = []
    for sess in range(N_SESSIONS):
        noise_scale = float(rng.uniform(0.8, 1.35))
        mic_gain = float(rng.uniform(0.85, 1.25))
        split = split_map[sess]
        for label_idx, label_name in enumerate(CLASSES):
            for _ in range(WINDOWS_PER_CLASS_PER_SESSION):
                if label_name == "normal":
                    vib, son = make_normal(rng, noise_scale, mic_gain)
                elif label_name == "frappe":
                    vib, son = make_frappe(rng, noise_scale, mic_gain)
                else:
                    vib, son = make_effraction(rng, noise_scale, mic_gain)
                feats = extract_features(vib, son)
                feats["label"] = label_idx
                feats["classe"] = label_name
                feats["session"] = sess
                feats["split"] = split
                rows.append(feats)

    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"dataset_lumiguard.csv: {len(df)} rows")
    print(df.groupby(["split", "classe"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    generate()