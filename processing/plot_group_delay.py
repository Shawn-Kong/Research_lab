import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

data_dir = Path(__file__).resolve().parent.parent / "data" / "pna" / "Mar_2_2026"
file = data_dir / "precal_aperture160pts_IFBW100_smooth17.csv"

df = pd.read_csv(file, skiprows=8, skipfooter=2, engine="python")

freq = df["Freq(Hz)"].values
phase_deg = df["S43(DEG)"].values

# Unwrap phase to remove 360-degree jumps
phase_rad = np.unwrap(np.deg2rad(phase_deg))

# Group delay: tau_g = -1/(2*pi) * d(phase)/d(freq)
dphi = np.gradient(phase_rad, freq)
group_delay = -dphi / (2 * np.pi)

# Convert to picoseconds
group_delay_ps = group_delay * 1e12
freq_ghz = freq / 1e9

# Filter to 5–20 GHz
mask = (freq_ghz >= 5) & (freq_ghz <= 20)
freq_ghz = freq_ghz[mask]
group_delay_ps = group_delay_ps[mask]

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(freq_ghz, group_delay_ps, linewidth=0.8)
ax.set_xlabel("Frequency (GHz)")
ax.set_ylabel("Group Delay (ps)")
ax.set_title("Group Delay — IFBW 100 Hz, Smooth 17")
ax.yaxis.set_major_locator(plt.MultipleLocator(1))
ax.grid(True, alpha=0.3)
plt.tight_layout()

fig.savefig(data_dir / "group_delay_IFBW100_smooth17.png", dpi=150)
plt.show()
