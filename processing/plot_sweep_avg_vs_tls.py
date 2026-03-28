"""
Plot average group delay vs TLS start frequency offset across all sweeps.

For each sweep in a multi-sweep group delay CSV:
  - Sweep 0 (baseline): y = mean(gd_sweep0[fmin:fmax])  in ps
  - Sweep N (N > 0):    y = mean(gd_sweepN[fmin:fmax] - gd_sweep0[fmin:fmax])  in ps

X-axis is the TLS start frequency offset relative to sweep 0, parsed from the
column headers (e.g. "gd_sweep1_s (TLS_start=234594.4GHz)" → offset = 15 GHz).

Usage:
    python plot_sweep_avg_vs_tls.py <csv_path> [--fmin 5] [--fmax 20]

Example:
    python plot_sweep_avg_vs_tls.py ../data/pna/2026_3_9/20260309_232854_2km_fiber_group_delay_2.csv
"""

import argparse
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def parse_tls_start(col_name: str) -> float | None:
    """Extract TLS_start value (GHz) from a column header string."""
    match = re.search(r"TLS_start=([\d.]+)GHz", col_name)
    return float(match.group(1)) if match else None


def plot_sweep_avg_vs_tls(csv_path, fmin=5, fmax=20):
    csv_path = Path(csv_path)
    df = pd.read_csv(csv_path)

    freq = df.iloc[:, 0].values  # GHz
    mask = (freq >= fmin) & (freq <= fmax)

    sweep_cols = df.columns[1:]  # all columns after freq

    # Parse TLS_start from headers
    tls_starts = []
    for col in sweep_cols:
        val = parse_tls_start(col)
        if val is None:
            raise ValueError(f"Could not parse TLS_start from column: '{col}'")
        tls_starts.append(val)

    tls_starts = np.array(tls_starts)
    tls_offsets = tls_starts - tls_starts[0]  # offset relative to sweep 0

    baseline_ps = df.iloc[:, 1].values * 1e12  # sweep 0 in ps
    baseline_band = baseline_ps[mask]

    y_values = []
    for i, col in enumerate(sweep_cols):
        gd_ps = df[col].values * 1e12
        gd_band = gd_ps[mask]
        y_values.append(np.mean(gd_band - baseline_band))

    y_values = np.array(y_values)

    # Compute wavelength from TLS_start[0]: λ (nm) = c / f
    c_m_s = 299792458.0
    wavelength_nm = round(c_m_s / (tls_starts[0] * 1e9) * 1e9)

    # --- plot ---
    plt.rcParams.update({
        "font.size": 20,
        "axes.titlesize": 22,
        "axes.labelsize": 20,
        "xtick.labelsize": 18,
        "ytick.labelsize": 18,
    })

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(tls_offsets, y_values, "o-", linewidth=1.2, markersize=5)

    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Group Delay (ps)")
    ax.set_title(f"{wavelength_nm}nm, Group Delay vs Frequency")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()

    out_path = csv_path.parent / (csv_path.stem + "_avg_vs_tls.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved to {out_path}")
    print(f"\n{'Sweep':>6}  {'TLS_start (GHz)':>16}  {'Offset (GHz)':>12}  {'y (ps)':>12}")
    print("-" * 54)
    for i, (tls, offset, y) in enumerate(zip(tls_starts, tls_offsets, y_values)):
        label = "baseline" if i == 0 else "diff"
        print(f"{i:>6}  {tls:>16.1f}  {offset:>12.1f}  {y:>12.4f}  ({label})")

    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Plot per-sweep average group delay vs TLS start offset"
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=str,
        default=r"C:\Users\kongx\Desktop\Xiangwei\Research_lab\data\pna\2026_3_9\20260309_232854_2km_fiber_group_delay_2.csv",
        help="Path to group delay CSV file",
    )
    parser.add_argument("--fmin", type=float, default=5, help="Min frequency in GHz (default: 5)")
    parser.add_argument("--fmax", type=float, default=20, help="Max frequency in GHz (default: 20)")
    args = parser.parse_args()

    plot_sweep_avg_vs_tls(args.csv_path, args.fmin, args.fmax)
