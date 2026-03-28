"""
De-embed IO grating coupler from CT440 transmission by envelope subtraction.

For each CSV the script:
  1. Detects local maxima (peaks) in the transmission spectrum.
  2. Fits a 3rd-order polynomial through the peaks (grating coupler envelope).
  3. Subtracts the envelope so the resulting curve shows only circuit features.

Usage:
    python plot_ct440_transmission_subtract_iograt.py [--data_dir <path>]
"""

import argparse
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "ct440", "2026-3-9_CT440"
)

HEADER_ROWS = 8


def load_ct440_csv(filepath: str) -> pd.DataFrame:
    return pd.read_csv(filepath, sep=";", skiprows=HEADER_ROWS)


def compute_envelope(wl, level, peak_distance=20, peak_prominence=5, poly_order=3):
    """Fit a polynomial envelope through detected peaks."""
    peaks, _ = find_peaks(level, distance=peak_distance, prominence=peak_prominence)
    # Center wavelengths to avoid polyfit conditioning warnings
    wl_center = wl.mean()
    coeffs = np.polyfit(wl[peaks] - wl_center, level[peaks], poly_order)
    envelope = np.poly1d(coeffs)(wl - wl_center)
    return envelope, peaks


def main(data_dir=DATA_DIR):
    fig_dir = os.path.join(data_dir, "figure")
    os.makedirs(fig_dir, exist_ok=True)

    files = sorted(f for f in os.listdir(data_dir) if f.endswith(".csv"))

    plt.rcParams.update({
        "font.size": 20,
        "axes.titlesize": 22,
        "axes.labelsize": 20,
        "xtick.labelsize": 18,
        "ytick.labelsize": 18,
        "legend.fontsize": 14,
    })

    for fname in files:
        df = load_ct440_csv(os.path.join(data_dir, fname))
        wl = df["Wavelength"].values
        level = df["Level"].values
        label = fname.replace(".csv", "").replace("transmission_", "")

        envelope, peak_idx = compute_envelope(wl, level)
        de_embedded = level - envelope

        # --- Two-panel figure: raw + envelope, then de-embedded ---
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

        # Top: raw data with envelope overlay
        ax1.plot(wl, level, linewidth=1, color="#1f77b4", label="Raw")
        ax1.plot(wl[peak_idx], level[peak_idx], "x", color="#d62728", label="Detected Peaks")
        ax1.plot(wl, envelope, "--k", linewidth=1.2, label=f"GC Envelope (order 3)")
        ax1.set_ylabel("Insertion Loss (dB)")
        ax1.set_title(f"{label}")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # Bottom: de-embedded
        ax2.plot(wl, de_embedded, linewidth=1, color="#2ca02c")
        ax2.set_xlabel("Wavelength (nm)")
        ax2.set_ylabel("Normalized Loss (dB)")
        ax2.set_title(f"{label}, De-embedded (GC envelope removed)")
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        out_path = os.path.join(fig_dir, fname.replace(".csv", "_de_embedded.png"))
        fig.savefig(out_path, dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="De-embed grating coupler via envelope subtraction"
    )
    parser.add_argument(
        "--data_dir", type=str, default=DATA_DIR,
        help="Directory containing CT440 CSV files",
    )
    args = parser.parse_args()

    main(data_dir=args.data_dir)
