"""
Plot CT440 transmission measurement data (insertion loss vs wavelength).
"""

import os

import pandas as pd
import matplotlib.pyplot as plt


DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "ct440", "2026-3-9_CT440"
)

HEADER_ROWS = 8  # Lines before "Wavelength;Level" header


def load_ct440_csv(filepath: str) -> pd.DataFrame:
    return pd.read_csv(filepath, sep=";", skiprows=HEADER_ROWS)


def main():
    fig_dir = os.path.join(DATA_DIR, "figure")
    os.makedirs(fig_dir, exist_ok=True)

    files = sorted(f for f in os.listdir(DATA_DIR) if f.endswith(".csv"))

    for fname in files:
        df = load_ct440_csv(os.path.join(DATA_DIR, fname))
        label = fname.replace(".csv", "").replace("transmission_", "")

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(df["Wavelength"], df["Level"], linewidth=0.8)
        ax.set_xlabel("Wavelength (nm)")
        ax.set_ylabel("Insertion Loss (dB)")
        ax.set_title(label)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()

        out_path = os.path.join(fig_dir, fname.replace(".csv", ".png"))
        fig.savefig(out_path, dpi=300)
        plt.close(fig)
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
