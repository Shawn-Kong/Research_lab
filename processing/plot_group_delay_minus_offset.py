"""
Subtract an offset group delay CSV from all sweeps of a main group delay CSV and plot.

Usage:
    python plot_group_delay_minus_offset.py [--main <main_csv>] [--offset <offset_csv>] [--fmin 5] [--fmax 20]

Example:
    python plot_group_delay_minus_offset.py
    python plot_group_delay_minus_offset.py --fmin 1 --fmax 15
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_group_delay_minus_offset(main_csv, offset_csv, fmin=5, fmax=20):
    main_csv = Path(main_csv)
    offset_csv = Path(offset_csv)

    df_main = pd.read_csv(main_csv)
    df_offset = pd.read_csv(offset_csv)

    freq = df_main.iloc[:, 0]
    offset_gd = df_offset.iloc[:, 1]  # single sweep in offset file

    # Number of sweeps in main file
    n_sweeps = df_main.shape[1] - 1

    mask = (freq >= fmin) & (freq <= fmax)
    freq_f = freq[mask]

    fig, ax = plt.subplots(figsize=(10, 6))

    for i in range(n_sweeps):
        col = df_main.columns[1 + i]
        gd = df_main.iloc[:, 1 + i]
        diff_ps = (gd - offset_gd) * 1e12  # s -> ps
        diff_f = diff_ps[mask]

        # Extract TLS label from column header if available
        label = f"Sweep {i}"
        if "TLS_start=" in col:
            tls_val = col.split("TLS_start=")[1].rstrip(")")
            label = f"Sweep {i} (TLS={tls_val})"

        ax.plot(freq_f, diff_f, linewidth=1, label=label)

    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Group Delay Difference (ps)")
    ax.set_title(f"Group Delay (all sweeps minus offset) ({fmin}-{fmax} GHz)")
    ax.grid(True)
    ax.legend(fontsize=7, loc="best")

    out_name = main_csv.stem + "_minus_offset.png"
    out_path = main_csv.parent / out_name
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved to {out_path}")
    return out_path


if __name__ == "__main__":
    default_main = r"C:\Users\kongx\Desktop\Xiangwei\Research_lab\data\pna\2026_3_6\20260306_203357_group_delay.csv"
    default_offset = r"C:\Users\kongx\Desktop\Xiangwei\Research_lab\data\pna\2026_3_6\ref2.csv"

    parser = argparse.ArgumentParser(description="Plot group delay with offset subtracted")
    parser.add_argument("--main", type=str, default=default_main, help="Path to main group delay CSV")
    parser.add_argument("--offset", type=str, default=default_offset, help="Path to offset group delay CSV")
    parser.add_argument("--fmin", type=float, default=5, help="Min frequency in GHz (default: 5)")
    parser.add_argument("--fmax", type=float, default=20, help="Max frequency in GHz (default: 20)")
    args = parser.parse_args()

    plot_group_delay_minus_offset(args.main, args.offset, args.fmin, args.fmax)
