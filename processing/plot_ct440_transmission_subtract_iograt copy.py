import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
import pandas as pd
import os

# --- 1. Load Your Data ---
# Replace 'your_data.csv' with your actual file path. 
# Assuming a standard 2-column CSV (Wavelength, Insertion Loss)
# wavelength = np.loadtxt('your_data.csv', delimiter=',', usecols=0)
# insertion_loss = np.loadtxt('your_data.csv', delimiter=',', usecols=1)
DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "ct440", "2026-3-9_CT440"
)

HEADER_ROWS = 8

def load_ct440_csv(filepath: str) -> pd.DataFrame:
    return pd.read_csv(filepath, sep=";", skiprows=HEADER_ROWS)

df = load_ct440_csv(os.path.join(DATA_DIR, "All_zero.csv"))
wavelength = df["Wavelength"].values
insertion_loss = df["Level"].values


# [For demonstration, generating dummy data that mimics your plot]
# wavelength = np.linspace(1270, 1300, 2000)
# gc_envelope = -22 - ((wavelength - 1285) / 8)**2 
# fringes = -15 * np.sin(2 * np.pi * (wavelength - 1270) / 1.3)**2
# insertion_loss = gc_envelope + fringes + np.random.normal(0, 0.2, 2000)

# [End dummy data generation]

# --- 2. Peak Detection ---
# 'distance' prevents it from finding multiple peaks on the same fringe.
# Adjust 'distance' or 'prominence' depending on the density of your actual data points.
peaks, _ = find_peaks(insertion_loss, distance=20, prominence=5)

peak_wavelengths = wavelength[peaks]
peak_losses = insertion_loss[peaks]

# --- 3. Curve Fitting (The GC Envelope) ---
# Fit a 3rd-order polynomial to the detected peaks.
# 3rd or 4th order usually perfectly captures the curve of grating couplers.
poly_coeffs = np.polyfit(peak_wavelengths, peak_losses, 3)
poly_func = np.poly1d(poly_coeffs)

# Calculate the continuous envelope across the whole wavelength range
fitted_envelope = poly_func(wavelength)

# --- 4. Normalization ---
# Subtract the GC envelope from the raw data
normalized_loss = insertion_loss - fitted_envelope

# --- 5. Plotting (Conference-Ready Verification) ---
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

# Top Plot: Raw data, peaks, and fitted envelope
ax1.plot(wavelength, insertion_loss, label='Raw Data', color='#1f77b4', linewidth=1)
ax1.plot(peak_wavelengths, peak_losses, 'x', color='#d62728', label='Detected Peaks')
ax1.plot(wavelength, fitted_envelope, '--', color='k', label='Fitted GC Envelope (3rd Order)')
ax1.set_ylabel('Insertion Loss (dB)')
ax1.set_title('Raw Data and Grating Coupler Envelope Extraction')
ax1.legend()
ax1.grid(True, alpha=0.3)

# Bottom Plot: Normalized Device Response
ax2.plot(wavelength, normalized_loss, label='Normalized Device Response', color='#2ca02c', linewidth=1)
ax2.set_xlabel('Wavelength (nm)')
ax2.set_ylabel('Normalized Loss (dB)')
ax2.set_title('Flattened Data (GC Envelope Removed)')
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()