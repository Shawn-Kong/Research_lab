"""
Generic plotting helpers for measurement data.
"""

import os

import pandas as pd
import matplotlib.pyplot as plt


def plot_scans(directory: str, wavelength_col: str = "Wavelength",
               level_col: str = "Level"):
    """
    Plot all CSV files in a directory as overlaid wavelength-vs-level traces.

    Each CSV should have columns for wavelength and level. The bias voltage
    is extracted from the filename (last two underscore-separated tokens
    before .csv are joined with '.').

    Args:
        directory: path to folder containing CSV files
        wavelength_col: name of the wavelength column
        level_col: name of the level/power column
    """
    fig, ax = plt.subplots()

    file_list = [f for f in os.listdir(directory) if f.endswith(".csv")]

    for fname in sorted(file_list):
        filepath = os.path.join(directory, fname)
        df = pd.read_csv(filepath)

        # Use first two columns if named columns don't match
        wl = df.columns[0]
        lv = df.columns[1]

        # Try extracting bias from filename
        parts = fname.rsplit(".", 1)[0].split("_")
        if len(parts) >= 2:
            label = parts[-2] + "." + parts[-1]
        else:
            label = fname

        ax.plot(df[wl], df[lv], label=label, linestyle="-")

    ax.set_xlabel("Wavelength (nm)")
    ax.set_ylabel("Level (dBm)")
    ax.legend(fontsize=7)
    plt.tight_layout()
    plt.show()


def plot_csv(filepath: str, x_col: int = 0, y_col: int = 1,
             xlabel: str = None, ylabel: str = None, title: str = None):
    """
    Quick plot of any two-column CSV file.

    Args:
        filepath: path to CSV
        x_col: column index for x-axis
        y_col: column index for y-axis
        xlabel/ylabel/title: optional axis labels
    """
    df = pd.read_csv(filepath)
    x = df.columns[x_col]
    y = df.columns[y_col]

    fig, ax = plt.subplots()
    ax.plot(df[x], df[y], linestyle="-")
    ax.set_xlabel(xlabel or x)
    ax.set_ylabel(ylabel or y)
    if title:
        ax.set_title(title)
    plt.tight_layout()
    plt.show()
