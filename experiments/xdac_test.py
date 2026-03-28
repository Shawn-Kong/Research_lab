"""
XDAC channel control test script.

Edit the CHANNEL_CONFIG dict below to set up each channel, then run.
Channels listed here will be configured and turned on; all others are untouched.
"""

import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from instruments.xdac import XDAC, RANGE_CODES

# -----------------------------------------------------------------------
# Per-channel configuration — edit this section
# -----------------------------------------------------------------------
#
#   channel number -> {
#       "enabled":      bool   — True = configure & apply voltage
#       "range_code":   int    — 1-7 (see RANGE_CODES for mapping)
#       "current_mA":   float  — compliance current in milliamps
#       "voltage_V":    float  — target output voltage in volts
#   }
#
CHANNEL_CONFIG = {
    1: {"enabled": True,  "range_code": 7, "current_mA": 50, "voltage_V": 2.46},
    2: {"enabled": False, "range_code": 7, "current_mA": 50, "voltage_V": 0.0},
    3: {"enabled": False, "range_code": 7, "current_mA": 50, "voltage_V": 0.0},
    4: {"enabled": True,  "range_code": 7, "current_mA": 50, "voltage_V": 5.0},
}

STABILIZE_DELAY_S = 3.0   # seconds to wait after applying voltages
# -----------------------------------------------------------------------


def configure_channel(xdac: XDAC, ch: int, cfg: dict) -> None:
    print(f"\n--- Channel {ch} ---")
    if not cfg["enabled"]:
        print(f"  Skipping (disabled)")
        return

    xdac.set_range(ch, cfg["range_code"])
    xdac.set_current_limit(ch, cfg["current_mA"])
    xdac.set_voltage(ch, cfg["voltage_V"])


def measure_channel(xdac: XDAC, ch: int, cfg: dict) -> None:
    if not cfg["enabled"]:
        return
    v = xdac.measure_voltage(ch)
    i = xdac.measure_current(ch)
    print(f"  CH{ch}  V = {v}   I = {i}")


def zero_channel(xdac: XDAC, ch: int, cfg: dict) -> None:
    if not cfg["enabled"]:
        return
    print(f"  Zeroing CH{ch}")
    xdac.zero_channel(ch)


def main():
    xdac = XDAC()   # uses defaults from instruments/xdac.py

    try:
        # --- Configure enabled channels ---
        print("\n=== Configuring channels ===")
        for ch, cfg in CHANNEL_CONFIG.items():
            configure_channel(xdac, ch, cfg)

        print(f"\nWaiting {STABILIZE_DELAY_S}s for outputs to stabilize...")
        time.sleep(STABILIZE_DELAY_S)

        # --- Measure enabled channels ---
        print("\n=== Measuring outputs ===")
        for ch, cfg in CHANNEL_CONFIG.items():
            measure_channel(xdac, ch, cfg)

        # --- Optional: zero all channels before locking ---
        # Uncomment the block below if you want outputs off before locking.
        #
        # print("\n=== Zeroing all enabled channels ===")
        # for ch, cfg in CHANNEL_CONFIG.items():
        #     zero_channel(xdac, ch, cfg)

        # --- Lock front panel ---
        print("\n=== Locking front panel ===")
        xdac.lock()

    finally:
        xdac.close()


if __name__ == "__main__":
    main()
