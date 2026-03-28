"""
Keysight PNA-X N5247A GPIB driver for LCA group delay measurements.
"""

import numpy as np


# def setup_for_group_delay(pna, start_hz: float, stop_hz: float,
#                           num_points: int, ch: int = 1,
#                           meas_param: str = "S43",
#                           meas_name: str = "MeasGD",
#                           if_bw_hz: float = 500.0,
#                           gd_aperture_pts: int = 160,
#                           smoothing_pts: int = 17):
#     """
#     Configure PNA-X for an LCA OO (Optical-Optical) group-delay measurement.

#     Loads the LCA macro, selects OO measurement type, then configures
#     sweep, IF bandwidth, group delay aperture, and smoothing.

#     Args:
#         pna: open VISA resource
#         start_hz: sweep start frequency in Hz
#         stop_hz: sweep stop frequency in Hz
#         num_points: number of sweep points
#         ch: PNA channel number
#         meas_param: S-parameter (e.g. "S43" for OO)
#         meas_name: measurement name on PNA
#         if_bw_hz: IF bandwidth in Hz
#         gd_aperture_pts: group delay aperture in points
#         smoothing_pts: number of points for smoothing
#     """
#     # Load the LCA macro (Utility > Macro > LCA)
#     pna.write("SYST:PRESet")
#     pna.write("SYST:MACRo:RUN \"LCA\"")
#     pna.query("*OPC?")

#     # Select OO measurement type
#     pna.write(f"SENS{ch}:LCA:MEASurement:TYPE OO")
#     pna.query("*OPC?")
#     print("after running pna.write(f'SENS1:LCA:MEASurement:TYPE OO')")

#     pna.write("INITiate:CONTinuous OFF")

#     # Delete default measurements from LCA macro, create S43 trace
#     pna.write(f"CALC{ch}:PARameter:DELete:ALL")
#     pna.write(f"CALC{ch}:PARameter:EXTended '{meas_name}','{meas_param}'")
#     pna.write(f"DISPlay:WINDow1:TRACe1:FEED '{meas_name}'")
#     pna.write(f"CALC{ch}:PARameter:SELect '{meas_name}'")
#     pna.write(f"CALC{ch}:FORMat GDEL")

#     pna.write(f"SENS{ch}:SWEep:TYPE LIN")
#     pna.write(f"SENS{ch}:SWEep:MODE SING")
#     pna.write(f"SENS{ch}:FREQuency:STARt {start_hz}")
#     pna.write(f"SENS{ch}:FREQuency:STOP {stop_hz}")
#     pna.write(f"SENS{ch}:SWEep:POINts {num_points}")

#     pna.write(f"SENS{ch}:BWIDth {if_bw_hz}")

#     # # Group Delay Aperture (points)
#     # pna.write(f"CALC{ch}:GDAPerture {gd_aperture_pts}")

#     # # Smoothing (percentage of sweep points)
#     # smoothing_pct = smoothing_pts / num_points * 100.0
#     # pna.write(f"CALC{ch}:SMOothing:STATe ON")
#     # pna.write(f"CALC{ch}:SMOothing:POINts {smoothing_pct}")

#     # Group Delay Aperture (Convert points to Percentage)
#     # gd_aperture_pct = (gd_aperture_pts / num_points) * 100.0
#     # pna.write(f"CALC{ch}:GDELay:APERture {gd_aperture_pct}")

#     # # Smoothing (Convert points to Percentage)
#     # smoothing_pct = (smoothing_pts / num_points) * 100.0
#     # pna.write(f"CALC{ch}:SMOothing:STATe ON")
#     # pna.write(f"CALC{ch}:SMOothing:APERture {smoothing_pct}")

#     pna.write("FORMat:DATA ASCii,0")

def setup_for_group_delay_from_file(pna,
                                    #file_path: str = r"C:\Users\kongx\Desktop\Xiangwei\Research_lab\instruments\2/.csa",
                                    file_path: str = r"C:\Documents and Settings\Administrator\Desktop\cdc\MAR3\2026_3_27_10km_1278nm.csa",
                                    start_hz: float = 1e9,
                                    stop_hz: float = 25e9,
                                    num_points: int = 1601,
                                    if_bw_hz: float = 500.0,
                                    ch: int = 1):
    """
    Recalls a known-good, perfectly calibrated LCA O/O state from a .csa file,
    then optionally adjusts sweep parameters.

    Args:
        pna: open VISA resource
        file_path: path to the .csa calibration archive on the PNA
        start_hz: sweep start frequency in Hz
        stop_hz: sweep stop frequency in Hz
        num_points: number of sweep points
        if_bw_hz: IF bandwidth in Hz
        ch: PNA channel number
    """
    pna.write(f"MMEMory:LOAD:CSARchive '{file_path}'")
    pna.query("*OPC?")

    pna.write(f"SENS{ch}:SWEep:TYPE LIN")
    pna.write(f"SENS{ch}:FREQuency:STARt {start_hz}")
    pna.write(f"SENS{ch}:FREQuency:STOP {stop_hz}")
    pna.write(f"SENS{ch}:SWEep:POINts {num_points}")
    pna.write(f"SENS{ch}:BWIDth {if_bw_hz}")

    pna.write("INITiate:CONTinuous OFF")
    pna.write("FORMat:DATA ASCii,0")
    pna.query("*OPC?")

# def read_group_delay(pna, meas_name: str = "MeasGD", ch: int = 1):
#     """
#     Trigger a single sweep, wait for completion, select the trace, and read arrays.
#     """
#     # Trigger the sweep
#     pna.write(f"INITiate{ch}:IMMediate")
    
#     # Wait for the sweep to finish (using your function or *OPC?)
#     wait_sweep_done(pna)
    
#     # CRITICAL: You must select the measurement before querying data!
#     pna.write(f"CALC{ch}:PARameter:SELect '{meas_name}'")

#     # Now ask for the X (Frequency) and Y (Group Delay) data
#     freqs_hz = np.array(pna.query_ascii_values(f"CALC{ch}:X?"))
#     gd_s = np.array(pna.query_ascii_values(f"CALC{ch}:DATA? FDATA"))

#     if freqs_hz.size != gd_s.size:
#         raise RuntimeError(f"Size mismatch: freqs={freqs_hz.size}, gd={gd_s.size}")

#     return freqs_hz, gd_s

def read_group_delay(pna, ch: int = 1):
    """
    Trigger a single sweep, wait for completion, select the trace by number, and read arrays.
    """
    # Trigger the sweep
    pna.write(f"INITiate{ch}:IMMediate")
    
    # Wait for the sweep to finish
    wait_sweep_done(pna)
    
    # CRITICAL FIX: Select the trace by its Measurement Number (1) instead of its Name
    pna.write(f"CALC{ch}:PARameter:MNUMber:SELect 1")

    # Now ask for the X (Frequency) and Y (Group Delay) data
    freqs_hz = np.array(pna.query_ascii_values(f"CALC{ch}:X?"))
    gd_s = np.array(pna.query_ascii_values(f"CALC{ch}:DATA? FDATA"))

    if freqs_hz.size != gd_s.size:
        raise RuntimeError(f"Size mismatch: freqs={freqs_hz.size}, gd={gd_s.size}")

    return freqs_hz, gd_s

# def read_group_delay(pna, ch: int = 1):
#     """
#     Trigger a single sweep and read back frequency + group delay arrays.

#     Returns:
#         (freqs_hz, gd_s) as numpy arrays
#     """
#     pna.write(f"INITiate{ch}:IMMediate")
#     wait_sweep_done(pna)

#     # freqs_hz = np.array(pna.query_ascii_values(f"SENS{ch}:FREQuency:DATA?"))
#     # gd_s = np.array(pna.query_ascii_values(f"CALC{ch}:DATA? FDATA"))
#     freqs_hz = np.array(pna.query_ascii_values(f"CALC{ch}:X?"))
#     gd_s = np.array(pna.query_ascii_values(f"CALC{ch}:DATA? FDATA"))

#     if freqs_hz.size != gd_s.size:
#         raise RuntimeError(f"Size mismatch: freqs={freqs_hz.size}, gd={gd_s.size}")

#     return freqs_hz, gd_s


def wait_sweep_done(pna):
    """Block until the current PNA operation completes."""
    pna.query("*OPC?")
