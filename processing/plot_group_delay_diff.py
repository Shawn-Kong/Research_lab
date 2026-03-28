"""
Plot the group delay difference between two sweeps from a PNA group delay CSV.

Usage:
    python plot_group_delay_diff.py <csv_path> [--sweep_a 0] [--sweep_b 9] [--fmin 5] [--fmax 20]

Example:
    python plot_group_delay_diff.py ../data/pna/2026_3_3/20260305_144405_group_delay.csv
    python plot_group_delay_diff.py ../data/pna/2026_3_3/20260305_144405_group_delay.csv --sweep_a 0 --sweep_b 5
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_group_delay_diff(csv_path, sweep_a=0, sweep_b=9, fmin=5, fmax=20):
    csv_path = Path(csv_path)
    df = pd.read_csv(csv_path)

    freq = df.iloc[:, 0]
    gd_a = df.iloc[:, 1 + sweep_a] * 1e12  # convert s -> ps
    gd_b = df.iloc[:, 1 + sweep_b] * 1e12

    diff_ps = gd_b - gd_a

    mask = (freq >= fmin) & (freq <= fmax)
    freq_f = freq[mask]
    diff_f = diff_ps[mask]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(freq_f, diff_f, "b-", linewidth=1)
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Group Delay Difference (ps)")
    ax.set_title(
        f"Group Delay Difference: Sweep {sweep_b} - Sweep {sweep_a} ({fmin}-{fmax} GHz)"
    )
    ax.grid(True)

    out_name = csv_path.stem + f"_diff_sweep{sweep_b}_minus_sweep{sweep_a}.png"
    out_path = csv_path.parent / out_name
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved to {out_path}")
    print(f"Mean diff: {diff_f.mean():.4f} ps")
    print(f"Max diff:  {diff_f.max():.4f} ps")
    print(f"Min diff:  {diff_f.min():.4f} ps")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot group delay difference between two sweeps")
    parser.add_argument("csv_path", nargs="?", type=str, \
                        default=r"C:\Users\kongx\Desktop\Xiangwei\Research_lab\data\pna\2026_3_5\20260305_153239_group_delay.csv", help="Path to group delay CSV file")
    parser.add_argument("--sweep_a", type=int, default=0, help="First sweep index (default: 0)")
    parser.add_argument("--sweep_b", type=int, default=9, help="Second sweep index (default: 9)")
    parser.add_argument("--fmin", type=float, default=5, help="Min frequency in GHz (default: 5)")
    parser.add_argument("--fmax", type=float, default=20, help="Max frequency in GHz (default: 20)")
    args = parser.parse_args()

    plot_group_delay_diff(args.csv_path, args.sweep_a, args.sweep_b, args.fmin, args.fmax)
