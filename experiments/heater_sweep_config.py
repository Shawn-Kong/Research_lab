"""
Configuration for heater_bias_gd_sweep_xdac.py
Edit this file before each run.
"""

# ---- Experiment label (used in folder & file names) ----
NAME = "sweep"

# ---- Fixed bias voltages (V) for heater channels 1–5 ----
# Channels NOT in SWEEP_CHANNELS stay at these values throughout.
# Channels IN SWEEP_CHANNELS use these as initial values only.
CH_VOLTAGES = {
    1: 0,
    2: 0.2,
    3: 0,
    4: 0.24,
    5: 0,
}

# ---- Sweep parameters ----
SWEEP_CHANNELS = [1, 3, 5]        # which channels to sweep together (1–5)
SWEEP_MIN      = 0.1        # start voltage (V)
SWEEP_MAX      = 0.3        # end voltage (V)
SWEEP_POINTS   = 3          # number of steps
SETTLE_TIME_S  = 0.5        # wait after each voltage change (s)

# ---- TLS settings ----
TLS_WAVELENGTH_NM = 1278.0
TLS_POWER_DBM     = 12.5
TLS_REPEATS       = 10         # number of TLS frequency steps per heater combo
TLS_STEP_GHZ      = 15.0       # TLS frequency increment (GHz)

# ---- PNA settings ----
IF_BW_HZ = 1000.0

# ---- Plot frequency range (GHz) ----
FMIN_GHZ = 5.0
FMAX_GHZ = 20.0
