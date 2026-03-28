"""
Heater bias sweep + PNA group delay measurement  –  XDAC version.

Edit heater_sweep_config.py before each run, then click "Run Python File".

For each voltage step on the chosen sweep channel(s):
  1. Set those XDAC channels to that voltage (all other channels remain at
     their fixed bias values).
  2. Wait for the heater to settle.
  3. Acquire one PNA group delay trace.
  4. Overlay-plot all traces (GD vs RF frequency) and save as PNG.
  5. Save a GD CSV and a bias-log CSV to
     data/Group_delay_searching/<timestamp>/.
"""

import csv
import itertools
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instruments import pna as pna_driver
from instruments import tls as tls_driver
from instruments.xdac import XDAC, RANGE_CODES
import pyvisa

from experiments.heater_sweep_config import (
    NAME, CH_VOLTAGES, SWEEP_CHANNELS, SWEEP_MIN, SWEEP_MAX, SWEEP_POINTS,
    SETTLE_TIME_S, TLS_WAVELENGTH_NM, TLS_POWER_DBM, TLS_REPEATS, TLS_STEP_GHZ,
    IF_BW_HZ, FMIN_GHZ, FMAX_GHZ,
)

# ---------------------------------------------------------------------------
# Instrument addresses  (rarely change — edit here if needed)
# ---------------------------------------------------------------------------
PNA_ADDR  = "GPIB0::15::INSTR"
TLS_ADDR  = "GPIB0::10::INSTR"
XDAC_IP   = "169.254.176.95"
XDAC_PORT = "5555"
XDAC_KEY  = "USUCSB8c001"

# ---------------------------------------------------------------------------
# Heater constants
# ---------------------------------------------------------------------------
HEATER_CHANNELS  = [1, 2, 3, 4, 5]
CURRENT_LIMIT_MA = 40
VOLTAGE_RANGE    = "±2.5V"
MAX_VOLTAGE_V    = 0.5          # software safety limit (V)


class HeaterArray:
    """Controls up to 5 XDAC channels as a heater array."""

    def __init__(self, xdac: XDAC, channels: list[int] = HEATER_CHANNELS):
        self._xdac = xdac
        self.channels = channels
        self._configure_channels()

    def _configure_channels(self) -> None:
        range_code = RANGE_CODES[VOLTAGE_RANGE]
        for ch in self.channels:
            self._xdac.set_range(ch, range_code)
            self._xdac.set_current_limit(ch, CURRENT_LIMIT_MA)
        print(
            f"HeaterArray: channels {self.channels} configured – "
            f"{VOLTAGE_RANGE} range, {CURRENT_LIMIT_MA} mA limit."
        )

    def _check_voltage(self, channel: int, voltage_V: float) -> None:
        if abs(voltage_V) > MAX_VOLTAGE_V:
            raise ValueError(
                f"CH{channel}: requested {voltage_V:.4f} V exceeds "
                f"safety limit of ±{MAX_VOLTAGE_V} V"
            )

    def set_voltage(self, channel: int, voltage_V: float) -> None:
        self._check_voltage(channel, voltage_V)
        self._xdac.set_voltage(channel, voltage_V)

    def apply_voltages(self, voltages: dict[int, float]) -> None:
        for ch, v in voltages.items():
            self._check_voltage(ch, v)
        for ch, v in voltages.items():
            self._xdac.set_voltage(ch, v)

    def measure(self, channel: int, retries: int = 3,
                delay: float = 0.5) -> tuple[float, float]:
        for attempt in range(retries):
            v_str = self._xdac.measure_voltage(channel)
            i_str = self._xdac.measure_current(channel)
            try:
                return float(v_str), float(i_str)
            except (ValueError, TypeError):
                print(
                    f"  HeaterArray: CH{channel} measure attempt {attempt + 1}/{retries} "
                    f"got V={v_str!r}, I={i_str!r} — retrying in {delay}s"
                )
                time.sleep(delay)
        print(f"  HeaterArray: CH{channel} measure failed after {retries} retries.")
        return float("nan"), float("nan")

    def zero_all(self) -> None:
        for ch in self.channels:
            self._xdac.zero_channel(ch)
        print("HeaterArray: all channels zeroed.")

    def close(self) -> None:
        self._xdac.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    t_start = time.time()

    # Validate
    for ch in SWEEP_CHANNELS:
        if ch not in HEATER_CHANNELS:
            raise ValueError(f"SWEEP_CHANNELS: channel {ch} is not in {HEATER_CHANNELS}")

    # Reset XDAC: connect, zero all channels, then close and reconnect fresh
    print("Resetting XDAC ...")
    try:
        xdac_reset = XDAC(ip=XDAC_IP, port=XDAC_PORT, key=XDAC_KEY)
        for ch in HEATER_CHANNELS:
            xdac_reset.zero_channel(ch)
        xdac_reset.close()
        print("XDAC reset complete (all channels zeroed).")
    except Exception as e:
        print(f"XDAC reset failed ({e}), reconnecting anyway ...")
    time.sleep(1.0)

    # Output directory
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_dir = (
        Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        / "data" / "Group_delay_searching" / f"{ts}_{NAME}"
    )
    save_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {save_dir}")

    # Connect instruments
    rm  = pyvisa.ResourceManager()
    pna = rm.open_resource(PNA_ADDR)
    tls = rm.open_resource(TLS_ADDR)
    for inst in (pna, tls):
        inst.timeout           = 20_000
        inst.write_termination = "\n"
        inst.read_termination  = "\n"

    print("PNA IDN:", pna.query("*IDN?").strip())
    print("TLS IDN:", tls.query("*IDN?").strip())

    xdac    = XDAC(ip=XDAC_IP, port=XDAC_PORT, key=XDAC_KEY)
    heaters = HeaterArray(xdac, channels=HEATER_CHANNELS)

    # Apply fixed bias to all channels
    fixed_voltages = dict(CH_VOLTAGES)
    heaters.apply_voltages(fixed_voltages)
    print("All heater channels set to fixed bias values.")
    time.sleep(1.0)

    # Configure PNA and TLS
    pna_driver.setup_for_group_delay_from_file(pna, if_bw_hz=IF_BW_HZ)
    tls_driver.setup_wavelength(tls, TLS_WAVELENGTH_NM, TLS_POWER_DBM)

    # Warm-up sweeps
    for w in range(2):
        pna_driver.read_group_delay(pna)
        print(f"[Warm-up {w + 1}/2] done")

    # Voltage sweep – Cartesian product of all sweep channel voltages
    sweep_voltages = np.linspace(SWEEP_MIN, SWEEP_MAX, SWEEP_POINTS)
    combos = list(itertools.product(sweep_voltages, repeat=len(SWEEP_CHANNELS)))
    n_combos = len(combos)

    measured_data = {ch: {"v": [], "i": []} for ch in HEATER_CHANNELS}
    combo_log     = []          # store (ch→V) dicts for each step
    gd_csv_names  = []
    plot_png_names = []

    sweep_label = ", ".join(f"CH{ch}" for ch in SWEEP_CHANNELS)
    print(
        f"\nSweeping [{sweep_label}]: "
        f"{SWEEP_MIN} V → {SWEEP_MAX} V ({SWEEP_POINTS} pts/ch, "
        f"{n_combos} combos total, {TLS_REPEATS} TLS steps each)\n"
    )

    plt.rcParams.update({
        "font.size":       20,
        "axes.titlesize":  22,
        "axes.labelsize":  20,
        "xtick.labelsize": 18,
        "ytick.labelsize": 18,
    })

    for idx, combo in enumerate(combos):
        # --- Set heater voltages for this combo ---
        voltages_this_step = {}
        for ch, v_set in zip(SWEEP_CHANNELS, combo):
            voltages_this_step[ch] = v_set
            fixed_voltages[ch] = v_set
            heaters.set_voltage(ch, v_set)
        combo_log.append(voltages_this_step)
        time.sleep(SETTLE_TIME_S)

        # Measure all heater channels
        meas_summary = []
        for ch in HEATER_CHANNELS:
            v_meas, i_meas = heaters.measure(ch)
            measured_data[ch]["v"].append(v_meas)
            measured_data[ch]["i"].append(i_meas)
            if ch in SWEEP_CHANNELS:
                meas_summary.append(f"CH{ch} {v_meas:.3f} V / {i_meas:.1f} mA")

        combo_str = ", ".join(
            f"CH{ch}={v:.4f}V" for ch, v in voltages_this_step.items()
        )
        print(
            f"\n[Combo {idx + 1}/{n_combos}] {combo_str}  "
            + "  ".join(meas_summary)
        )

        # --- Reset TLS to starting wavelength for this combo ---
        tls_driver.setup_wavelength(tls, TLS_WAVELENGTH_NM, TLS_POWER_DBM)

        # --- TLS sweep (same logic as pna_group_delay.py) ---
        tls_freqs_before = []
        tls_freqs_after  = []
        gd_traces_s      = []
        freqs_hz         = None

        for k in range(TLS_REPEATS):
            freqs_hz, gd_s = pna_driver.read_group_delay(pna)
            gd_traces_s.append(gd_s)

            if k < TLS_REPEATS - 1:
                f_before, f_after = tls_driver.step_plus_15ghz(tls, TLS_STEP_GHZ)
            else:
                f_before = tls_driver.parse_freq_ghz(tls.query("F?"))
                f_after = f_before

            tls_freqs_before.append(f_before)
            tls_freqs_after.append(f_after)

            print(
                f"  [TLS {k + 1}/{TLS_REPEATS}] "
                f"TLS {f_before:.1f} -> {f_after:.1f} GHz  "
                f"GD_mean={np.mean(gd_s) * 1e12:.2f} ps"
            )

        freq_GHz = freqs_hz / 1e9
        n_pts    = len(freqs_hz)

        # --- Save per-combo group delay CSV ---
        combo_tag = "_".join(f"CH{ch}={voltages_this_step[ch]:.4f}V"
                             for ch in SWEEP_CHANNELS)
        gd_csv = save_dir / f"{ts}_{NAME}_combo{idx}_{combo_tag}_gd.csv"
        with open(gd_csv, "w", newline="") as f:
            writer = csv.writer(f)
            header = ["freq_GHz"] + [
                f"gd_sweep{k}_s (TLS_start={tls_freqs_before[k]:.1f}GHz)"
                for k in range(TLS_REPEATS)
            ]
            writer.writerow(header)
            for j in range(n_pts):
                row = [freq_GHz[j]] + [gd_traces_s[k][j] for k in range(TLS_REPEATS)]
                writer.writerow(row)
        gd_csv_names.append(gd_csv.name)
        print(f"  GD CSV saved: {gd_csv.name}")

        # --- Save per-combo plot ---
        mask = (freq_GHz >= FMIN_GHZ) & (freq_GHz <= FMAX_GHZ)
        cmap = plt.get_cmap("viridis", TLS_REPEATS)

        fig, ax = plt.subplots(figsize=(14, 7))
        for k in range(TLS_REPEATS):
            ax.plot(
                freq_GHz[mask],
                gd_traces_s[k][mask] * 1e12,
                color=cmap(k),
                linewidth=1.2,
                label=f"TLS {tls_freqs_before[k]:.1f} GHz",
            )

        ax.set_xlabel("Frequency (GHz)")
        ax.set_ylabel("Group Delay (ps)")
        ax.set_title(f"{NAME} combo {idx}  –  {combo_str}")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=10, loc="upper right", ncol=2)
        plt.tight_layout()

        plot_png = save_dir / f"{ts}_{NAME}_combo{idx}_{combo_tag}_gd.png"
        fig.savefig(plot_png, dpi=150, bbox_inches="tight")
        plt.close(fig)
        plot_png_names.append(plot_png.name)
        print(f"  Plot saved: {plot_png.name}")

    # Save bias log CSV (one row per combo)
    bias_csv = save_dir / f"{ts}_{NAME}_bias_log.csv"
    fixed_base = dict(CH_VOLTAGES)

    bias_header = ["index"]
    for ch in HEATER_CHANNELS:
        bias_header += [f"ch{ch}_V_set", f"ch{ch}_V_meas", f"ch{ch}_I_meas_mA"]
    bias_header += ["gd_csv", "plot_png"]

    with open(bias_csv, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(bias_header)
        for i in range(n_combos):
            row = [i]
            for ch in HEATER_CHANNELS:
                if ch in SWEEP_CHANNELS:
                    v_set = combo_log[i][ch]
                else:
                    v_set = fixed_base[ch]
                row.append(f"{v_set:.4f}")
                row.append(f"{measured_data[ch]['v'][i]:.4f}")
                row.append(f"{measured_data[ch]['i'][i]:.4f}")
            row += [gd_csv_names[i], plot_png_names[i]]
            writer.writerow(row)
    print(f"\nBias log CSV saved: {bias_csv}")

    # Shutdown
    heaters.zero_all()
    heaters.close()
    pna.close()
    tls.close()

    elapsed = time.time() - t_start
    mins, secs = divmod(elapsed, 60)
    print(f"\nDone. Total elapsed time: {int(mins)}m {secs:.1f}s")


if __name__ == "__main__":
    main()
