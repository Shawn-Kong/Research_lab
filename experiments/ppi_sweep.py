"""
Ppi voltage sweep experiment.

Sweeps a Keithley source voltage while measuring optical power with a Newport
power meter. Supports both Keithley 2401 (SCPI) and 2602 (TSP) models.

Usage:
    python -m experiments.ppi_sweep --model 2401 --gpib 4 --min-v 0.0 --max-v 0.4 --points 101 --name MZI_a_Ppi
    python -m experiments.ppi_sweep --model 2602 --gpib 4 --min-v 0.0 --max-v 0.4 --points 101 --vb 2.8 --name MZI_b_Ppi
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instruments import newport_power_meter as newport
from instruments.keithley_2401 import Keithley2401
from instruments.keithley_2602 import Keithley2602


def run_sweep_2401(gpib: int, min_v: float, max_v: float, points: int,
                   compliance: str, settle_time: float):
    """Run sweep with Keithley 2401."""
    keith = Keithley2401(gpib, compliance=compliance)
    newport_id = newport.init_and_get_id()
    time.sleep(2)

    voltages = np.linspace(min_v, max_v, points)
    currents = np.zeros_like(voltages)
    pd_power = np.zeros_like(voltages)

    print("Starting sweep...")
    for idx, v in enumerate(voltages):
        keith.set_voltage(v)
        time.sleep(settle_time)
        currents[idx] = keith.read_current()
        pd_power[idx] = newport.read_power(newport_id)
        time.sleep(0.1)

    keith.close()
    newport.shutdown()

    return pd.DataFrame({
        "V_Keithley_A": voltages,
        "I_Keithley_A": currents,
        "PD_Power": pd_power,
    })


def run_sweep_2602(gpib: int, min_v: float, max_v: float, points: int,
                   compliance: float, vb: float, settle_time: float):
    """Run sweep with Keithley 2602 (smua sweeps, smub fixed bias)."""
    keith = Keithley2602(gpib)
    keith.configure_smua(voltage=0.0, current_limit=compliance)
    keith.configure_smub(voltage=vb, current_limit=compliance)

    newport_id = newport.init_and_get_id()
    time.sleep(2)

    voltages = np.linspace(min_v, max_v, points)
    keith_ia = np.zeros_like(voltages)
    keith_ib = np.zeros_like(voltages)
    pd_power = np.zeros_like(voltages)

    print("Starting sweep...")
    for idx, v in enumerate(voltages):
        keith.set_voltages(v, vb)
        time.sleep(settle_time)
        keith_ia[idx], keith_ib[idx] = keith.read_currents()
        pd_power[idx] = newport.read_power(newport_id)
        time.sleep(0.1)

    keith.close()
    newport.shutdown()

    return pd.DataFrame({
        "V_Keithley_A": voltages,
        "V_Keithley_B": vb * np.ones_like(voltages),
        "I_Keithley_A": keith_ia,
        "I_Keithley_B": keith_ib,
        "PD_Power": pd_power,
    })


def main():
    parser = argparse.ArgumentParser(description="Ppi voltage sweep with Keithley + Newport")
    parser.add_argument("--model", choices=["2401", "2602"], default="2401",
                        help="Keithley model to use")
    parser.add_argument("--gpib", type=int, default=4, help="GPIB address")
    parser.add_argument("--min-v", type=float, default=0.0, help="Min sweep voltage")
    parser.add_argument("--max-v", type=float, default=0.4, help="Max sweep voltage")
    parser.add_argument("--points", type=int, default=101, help="Number of sweep points")
    parser.add_argument("--compliance", type=str, default="0.04", help="Current compliance")
    parser.add_argument("--vb", type=float, default=2.8,
                        help="SMUB fixed bias voltage (2602 only)")
    parser.add_argument("--settle", type=float, default=0.2, help="Settle time (s)")
    parser.add_argument("--name", type=str, default="DUT", help="DUT/measurement name")
    args = parser.parse_args()

    if args.model == "2401":
        df = run_sweep_2401(args.gpib, args.min_v, args.max_v, args.points,
                            args.compliance, args.settle)
    else:
        df = run_sweep_2602(args.gpib, args.min_v, args.max_v, args.points,
                            float(args.compliance), args.vb, args.settle)

    print(df)

    save_dir = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "data" / "ppi"
    save_dir.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y-%m-%d_%H-%M")
    out_file = save_dir / f"{timestamp}_{args.name}_Keithley_Newport.csv"
    df.to_csv(out_file, index=False)
    print(f"Saved: {out_file}")


if __name__ == "__main__":
    main()
