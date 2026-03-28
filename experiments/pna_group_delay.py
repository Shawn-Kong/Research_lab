"""
PNA + TLS group delay measurement.

Measures group delay on a Keysight PNA N5247A while stepping an EXFO T100S-HP
tunable laser source. Saves results to CSV.

Usage:
    python -m experiments.pna_group_delay
    python -m experiments.pna_group_delay --repeats 5 --pna-addr "GPIB0::15::INSTR"
"""

import argparse
import csv
import os
import sys
from datetime import datetime

import numpy as np
import pyvisa
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instruments import pna as pna_driver
from instruments import tls as tls_driver


def main():
    parser = argparse.ArgumentParser(description="PNA + TLS group delay measurement")
    parser.add_argument("--pna-addr", default="GPIB0::15::INSTR", help="PNA VISA address")
    parser.add_argument("--tls-addr", default="GPIB0::10::INSTR", help="TLS VISA address")
    parser.add_argument("--repeats", type=int, default=10, help="Number of TLS steps/sweeps")
    parser.add_argument("--if-bw", type=float, default=1000.0,
                        help="PNA IF bandwidth (Hz)")
    parser.add_argument("--tls-wavelength", type=float, default=1278.0,
                        help="Starting TLS wavelength (nm)")
    parser.add_argument("--tls-power", type=float, default=13.0,
                        help="TLS output power (dBm)")
    parser.add_argument("--tls-step-ghz", type=float, default=15,
                        help="TLS frequency step (GHz)")
    args = parser.parse_args()

    rm = pyvisa.ResourceManager()
    pna = rm.open_resource(args.pna_addr)
    tls = rm.open_resource(args.tls_addr)

    for inst in (pna, tls):
        inst.timeout = 20000
        inst.write_termination = "\n"
        inst.read_termination = "\n"

    print("PNA *IDN?:", pna.query("*IDN?").strip())
    print("TLS *IDN?:", tls.query("*IDN?").strip())

    pna_driver.setup_for_group_delay_from_file(
        pna,
        if_bw_hz=args.if_bw,
    )
    tls_driver.setup_wavelength(tls, args.tls_wavelength, args.tls_power)

    # Two warm-up measurements at default wavelength (discarded)
    for w in range(2):
        pna_driver.read_group_delay(pna)
        print(f"[Warm-up {w+1}/2] done")

    tls_freqs_before = []
    tls_freqs_after = []
    gd_traces_s = []
    freqs_hz = None

    for k in range(args.repeats):
        freqs_hz, gd_s = pna_driver.read_group_delay(pna)
        gd_traces_s.append(gd_s)

        if k < args.repeats - 1:
            f_before, f_after = tls_driver.step_plus_15ghz(tls, args.tls_step_ghz)
        else:
            f_before = tls_driver.parse_freq_ghz(tls.query("F?"))
            f_after = f_before

        tls_freqs_before.append(f_before)
        tls_freqs_after.append(f_after)

        print(f"[{k+1}/{args.repeats}] Captured GD. "
              f"TLS {f_before:.1f} -> {f_after:.1f} GHz")

    # Save CSV
    save_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "pna", "2026_3_9"
    )
    os.makedirs(save_dir, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_csv = os.path.join(save_dir, f"{ts}_group_delay.csv")

    num_points = len(freqs_hz)
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        header = ["freq_GHz"] + [
            f"gd_sweep{k}_s (TLS_start={tls_freqs_before[k]:.1f}GHz)"
            for k in range(args.repeats)
        ]
        w.writerow(header)

        for i in range(num_points):
            row = [freqs_hz[i] / 1e9]
            row += [gd_traces_s[k][i] for k in range(args.repeats)]
            w.writerow(row)

    print(f"\nSaved: {out_csv}")

    # Plot (5–20 GHz only)
    freq_GHz = freqs_hz / 1e9
    mask = (freq_GHz >= 5) & (freq_GHz <= 20)
    plt.figure()
    for k in range(args.repeats):
        plt.plot(freq_GHz[mask], gd_traces_s[k][mask] * 1e12,
                 label=f"Sweep {k} (TLS {tls_freqs_before[k]:.1f} GHz)")
    plt.xlabel("Frequency (GHz)")
    plt.ylabel("Group Delay (ps)")
    plt.title("PNA Group Delay (5–20 GHz)")
    plt.ticklabel_format(axis='y', style='plain', useOffset=False)
    plt.grid(True)
    plt.legend(fontsize=8)
    plt.tight_layout()
    out_png = os.path.join(save_dir, f"{ts}_group_delay_5to20GHz.png")
    plt.savefig(out_png, dpi=150)
    print(f"Plot saved: {out_png}")
    plt.show()


if __name__ == "__main__":
    main()
