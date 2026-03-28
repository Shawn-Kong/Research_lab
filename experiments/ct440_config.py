"""
CT440 configuration file generator.

Writes a JSON config file used by ct440_scan.py and the CT440 instrument driver.

Usage:
    python -m experiments.ct440_config
    (Edit the 'vals' dictionary below before running)
"""

import json
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

vals = {
    "DUT": "4C07_WDMCRYODR",
    "MIN_VOLTAGE": -4,        # V
    "MAX_VOLTAGE": 0,         # V
    "NUM_POINTS": 5,
    "CURRENT_COMPLIANCE": "2e-3",  # A
    "HOLD_VOLTAGE": 0,        # V

    "WL_START": 1297.0,       # nm
    "WL_END": 1302.0,         # nm
    "SCAN_RESOLUTION": 100,   # pm
    "LASER_POWER": 1,         # mW
    "SAVE_DIR": "./data/ct440",
}

file_name = os.path.join(_REPO_ROOT, "config", "ct440_config.json")


def main():
    # Create SAVE_DIR if it doesn't exist
    if not os.path.isdir(vals["SAVE_DIR"]):
        os.makedirs(vals["SAVE_DIR"], exist_ok=True)
        print(f"Created SAVE_DIR: {vals['SAVE_DIR']}")
    else:
        print("Requested SAVE_DIR already exists.")

    # Ensure config/ directory exists
    os.makedirs(os.path.dirname(file_name), exist_ok=True)

    with open(file_name, "w") as json_file:
        json.dump(vals, json_file, indent=4)
    print(f".json updated successfully: {file_name}")


if __name__ == "__main__":
    main()
