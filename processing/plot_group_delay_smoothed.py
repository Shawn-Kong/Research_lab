import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

data_dir = Path(__file__).resolve().parent.parent / "data" / "pna" / "Mar_2_2026"

files = sorted(data_dir.glob("*.csv"))


def load_data(filepath):
    df = pd.read_csv(filepath, skiprows=8, skipfooter=2, engine="python")
    freq = df["Freq(Hz)"].values
    phase_deg = df["S43(DEG)"].values
    phase_rad = np.unwrap(np.deg2rad(phase_deg))
    return freq, phase_rad


def group_delay_raw(freq, phase_rad):
    """Standard group delay: tau_g = -1/(2*pi) * d(phi)/d(f)"""
    dphi = np.gradient(phase_rad, freq)
    return freq, -dphi / (2 * np.pi)


def group_delay_moving_avg(freq, phase_rad, n=10):
    """Method 1: Raw group delay smoothed by averaging over n neighboring points."""
    _, gd = group_delay_raw(freq, phase_rad)
    kernel = np.ones(n) / n
    gd_smooth = np.convolve(gd, kernel, mode="same")
    return freq, gd_smooth


def group_delay_aperture(freq, phase_rad, aperture=10):
    """Method 2: Group delay computed with a finite aperture of `aperture` points.
    tau_g = -1/(2*pi) * (phi[i+aperture] - phi[i]) / (f[i+aperture] - f[i])
    One value per aperture block."""
    n_blocks = len(freq) // aperture
    freq_mid = np.empty(n_blocks)
    gd = np.empty(n_blocks)
    for i in range(n_blocks):
        i_start = i * aperture
        i_end = i_start + aperture
        dphi = phase_rad[i_end] - phase_rad[i_start] if i_end < len(freq) else phase_rad[-1] - phase_rad[i_start]
        df = freq[i_end] - freq[i_start] if i_end < len(freq) else freq[-1] - freq[i_start]
        freq_mid[i] = (freq[i_start] + freq[min(i_end, len(freq) - 1)]) / 2
        gd[i] = -dphi / (2 * np.pi * df)
    return freq_mid, gd


def label_from_filename(fname):
    """Extract a short label from the filename."""
    name = Path(fname).stem
    parts = name.split("_")
    ifbw = [p for p in parts if p.startswith("IFBW")][0]
    smooth = [p for p in parts if p.startswith("smooth")][0]
    suffix = ""
    for p in parts:
        if p in ("2", "3"):
            suffix = f" (#{p})"
    return f"{ifbw}, {smooth}{suffix}"


# --- One figure per CSV, both methods overlaid on one plot ---
for fpath in files:
    freq, phase_rad = load_data(fpath)
    label = label_from_filename(fpath)

    # Method 1: Moving average
    f_ma, gd_ma = group_delay_moving_avg(freq, phase_rad, n=10)
    f_ma_ghz = f_ma / 1e9
    gd_ma_ps = gd_ma * 1e12
    mask_ma = (f_ma_ghz >= 5) & (f_ma_ghz <= 20)

    # Method 2: 10-point aperture
    f_ap, gd_ap = group_delay_aperture(freq, phase_rad, aperture=10)
    f_ap_ghz = f_ap / 1e9
    gd_ap_ps = gd_ap * 1e12
    mask_ap = (f_ap_ghz >= 5) & (f_ap_ghz <= 20)

    # Method 3: 10-point moving average applied to 10-point aperture
    # First compute aperture, then smooth with moving average
    f_ap_full, gd_ap_full = group_delay_aperture(freq, phase_rad, aperture=10)
    kernel = np.ones(10) / 10
    gd_ap_smooth = np.convolve(gd_ap_full, kernel, mode="same")
    f_ap_s_ghz = f_ap_full / 1e9
    gd_ap_s_ps = gd_ap_smooth * 1e12
    mask_ap_s = (f_ap_s_ghz >= 5) & (f_ap_s_ghz <= 20)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(f_ma_ghz[mask_ma], gd_ma_ps[mask_ma], linewidth=0.8,
            label="10-pt Moving Avg")
    ax.plot(f_ap_ghz[mask_ap], gd_ap_ps[mask_ap], linewidth=0.8,
            marker="o", markersize=3, label="10-pt Aperture")
    ax.plot(f_ap_s_ghz[mask_ap_s], gd_ap_s_ps[mask_ap_s], linewidth=0.8,
            label="10-pt Avg + 10-pt Aperture")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Group Delay (ps)")
    ax.set_title(f"Group Delay — {label}")
    ax.yaxis.set_major_locator(plt.MultipleLocator(5))
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    # Save to data directory
    save_name = fpath.stem + "_group_delay_smoothed.png"
    fig.savefig(data_dir / save_name, dpi=150)

plt.show()
