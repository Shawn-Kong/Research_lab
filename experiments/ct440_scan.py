"""
CT440 optical scan experiment with 1 or 2 Keithleys.

Performs CT440 wavelength scans at each Keithley bias voltage.
Supports single-Keithley or dual-Keithley (two channels) operation.

Usage:
    python -m experiments.ct440_scan --config config/ct440_config.json --keithleys 1 --gpib1 25
    python -m experiments.ct440_scan --config config/ct440_config.json --keithleys 2 --gpib1 26 --gpib2 25 --repeats 100 --wait 10
"""

import argparse
import time
import os
import sys

import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from instruments import ct440 as CT440
from instruments.keithley_2401 import Keithley2401


def run_single_keithley(config_file: str, gpib: int, num_repeats: int, wait_min: float):
    """Run CT440 scans with a single Keithley."""
    (DUT, MIN_VOLTAGE, MAX_VOLTAGE, NUM_POINTS, CURR_COMP, HOLD_VOLTAGE,
     WL_START, WL_END, SCAN_RES, LASER_POWER, SAVE_DIR) = CT440.loadConfig(config_file)

    uiHandle = CT440.init()

    CT440.setLaser(uiHandle, eEnable=CT440.ENABLE, wlMin=WL_START, wlMax=WL_END)
    CT440.setScan(uiHandle, power=LASER_POWER, wlStart=WL_START, wlEnd=WL_END, res=SCAN_RES)
    CT440.setDetector(uiHandle)

    refStatus = input("Prepare CT440 for reference scan. Unplug DUT.\nReady for reference? y/n\n")
    while refStatus != "y":
        refStatus = input()
    CT440.updateRef(uiHandle)

    keith = Keithley2401(gpib, compliance=CURR_COMP)
    voltList = np.linspace(float(MAX_VOLTAGE), float(MIN_VOLTAGE), NUM_POINTS)
    currList = []

    scanFiles = pd.DataFrame(columns=["fileName", "bias"])

    input("Reconnect DUT\nStart sweeps? y/n\n")

    os.makedirs(SAVE_DIR, exist_ok=True)

    for meas_idx in range(num_repeats):
        print(f"\nStarting sweep {meas_idx + 1}/{num_repeats}")

        for i, v in enumerate(voltList):
            keith.set_voltage(v)
            time.sleep(0.01)
            current = keith.read_current()
            currList.append(current)
            print(f"V = {v}, I = {current}")

            CT440.doScan(uiHandle)
            savedScan = CT440.saveScan(uiHandle, SAVE_DIR, dut_name=DUT,
                                       scanNum=v, sweepIndex=meas_idx)
            newRow = pd.DataFrame([{"fileName": savedScan, "bias": round(v, 2)}])
            scanFiles = pd.concat([scanFiles, newRow], ignore_index=True)

        keith.set_voltage(float(HOLD_VOLTAGE))

        if meas_idx < num_repeats - 1 and wait_min > 0:
            print(f"Waiting {wait_min} minutes...")
            time.sleep(wait_min * 60)

    CT440.setLaser(uiHandle, eEnable=CT440.DISABLE)
    CT440.close(uiHandle)
    keith.close(hold_voltage=float(HOLD_VOLTAGE))

    return scanFiles


def run_dual_keithley(config_file: str, gpib1: int, gpib2: int,
                      num_repeats: int, wait_min: float):
    """Run CT440 scans with two Keithleys (sweep each channel separately)."""
    (DUT, MIN_VOLTAGE, MAX_VOLTAGE, NUM_POINTS, CURR_COMP, HOLD_VOLTAGE,
     WL_START, WL_END, SCAN_RES, LASER_POWER, SAVE_DIR) = CT440.loadConfig(config_file)

    uiHandle = CT440.init()

    CT440.setLaser(uiHandle, eEnable=CT440.ENABLE, wlMin=WL_START, wlMax=WL_END)
    CT440.setScan(uiHandle, power=LASER_POWER, wlStart=WL_START, wlEnd=WL_END, res=SCAN_RES)
    CT440.setDetector(uiHandle)

    refStatus = input("Prepare CT440 for reference scan. Unplug DUT.\nReady for reference? y/n\n")
    while refStatus != "y":
        refStatus = input()
    CT440.updateRef(uiHandle)

    keith1 = Keithley2401(gpib1, compliance=CURR_COMP)
    keith2 = Keithley2401(gpib2, compliance=CURR_COMP)
    voltList = np.linspace(float(MAX_VOLTAGE), float(MIN_VOLTAGE), NUM_POINTS)

    scanFiles = pd.DataFrame(columns=["fileName", "bias"])

    input("Reconnect DUT\nStart sweeps? y/n\n")

    os.makedirs(SAVE_DIR, exist_ok=True)

    for meas_idx in range(1, num_repeats + 1):
        print(f"\nStarting sweep {meas_idx}/{num_repeats}")

        # Sweep Keithley 1
        for i, v in enumerate(voltList):
            keith1.set_voltage(v)
            time.sleep(0.01)
            current = keith1.read_current()
            print(f"K1: V = {v}, I = {current}")

            CT440.doScan(uiHandle)
            savedScan = CT440.saveScan(uiHandle, SAVE_DIR, dut_name=DUT,
                                       scanNum=v, sweepIndex=meas_idx, channel="1")
            newRow = pd.DataFrame([{"fileName": savedScan, "bias": round(v, 2)}])
            scanFiles = pd.concat([scanFiles, newRow], ignore_index=True)

        keith1.set_voltage(float(HOLD_VOLTAGE))

        # Sweep Keithley 2
        for i, v in enumerate(voltList):
            keith2.set_voltage(v)
            time.sleep(0.01)
            current = keith2.read_current()
            print(f"K2: V = {v}, I = {current}")

            CT440.doScan(uiHandle)
            savedScan = CT440.saveScan(uiHandle, SAVE_DIR, dut_name=DUT,
                                       scanNum=v, sweepIndex=meas_idx, channel="2")
            newRow = pd.DataFrame([{"fileName": savedScan, "bias": round(v, 2)}])
            scanFiles = pd.concat([scanFiles, newRow], ignore_index=True)

        keith2.set_voltage(float(HOLD_VOLTAGE))

        if meas_idx < num_repeats and wait_min > 0:
            print(f"Waiting {wait_min} minutes...")
            time.sleep(wait_min * 60)

    CT440.setLaser(uiHandle, eEnable=CT440.DISABLE)
    CT440.close(uiHandle)
    keith1.close(hold_voltage=float(HOLD_VOLTAGE))
    keith2.close(hold_voltage=float(HOLD_VOLTAGE))

    return scanFiles


def main():
    parser = argparse.ArgumentParser(description="CT440 scan with Keithley bias sweep")
    parser.add_argument("--config", type=str, default="config/ct440_config.json",
                        help="Path to CT440 JSON config file")
    parser.add_argument("--keithleys", type=int, choices=[1, 2], default=1,
                        help="Number of Keithleys")
    parser.add_argument("--gpib1", type=int, default=25, help="GPIB address for Keithley 1")
    parser.add_argument("--gpib2", type=int, default=26, help="GPIB address for Keithley 2")
    parser.add_argument("--repeats", type=int, default=1, help="Number of measurement repeats")
    parser.add_argument("--wait", type=float, default=0, help="Wait time between repeats (min)")
    args = parser.parse_args()

    if args.keithleys == 1:
        scanFiles = run_single_keithley(args.config, args.gpib1, args.repeats, args.wait)
    else:
        scanFiles = run_dual_keithley(args.config, args.gpib1, args.gpib2,
                                       args.repeats, args.wait)

    print("\nAll scans complete.")
    print(scanFiles)


if __name__ == "__main__":
    main()
