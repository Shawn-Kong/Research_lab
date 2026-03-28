"""
Keithley 2401 SourceMeter SCPI driver.

Provides a class that holds a single VISA resource, fixing the bug in the
original keithley_functions.py where a new ResourceManager was created on
every call.
"""

import pyvisa
import numpy as np
import time


class Keithley2401:
    def __init__(self, gpib_address: int, compliance: str = "0.04",
                 voltage_range: float = 20.0):
        """
        Open connection and configure as voltage source measuring current.

        Args:
            gpib_address: GPIB address (e.g. 25)
            compliance: current compliance string (e.g. "0.04" for 40 mA)
            voltage_range: source voltage range in V
        """
        self.rm = pyvisa.ResourceManager()
        self.inst = self.rm.open_resource(f"GPIB0::{gpib_address}::INSTR")
        self.inst.timeout = 10000

        idn = self.inst.query("*IDN?")
        print(f"Keithley 2401 IDN: {idn.strip()}")

        self.inst.write("*RST")
        self.inst.write("*CLS")
        self.inst.write(":SOUR:FUNC VOLT")
        self.inst.write(":SOUR:VOLT:MODE FIXED")
        self.inst.write(f":SOUR:VOLT:RANG {voltage_range}")
        self.inst.write(":SOUR:VOLT:LEV 0")
        self.inst.write(f":SENS:CURR:PROT {compliance}")
        self.inst.write(':SENS:FUNC "CURR"')
        self.inst.write(":SENS:CURR:RANG:AUTO ON")
        self.inst.write(":FORM:ELEM CURR")
        self.inst.write(":OUTP ON")

    def set_voltage(self, v: float):
        """Set the source voltage."""
        self.inst.write(f":SOUR:VOLT:LEV {v}")

    def read_current(self) -> float:
        """Read measured current (A)."""
        resp = self.inst.query(":READ?")
        return float(resp.strip().split(",")[0])

    def run_iv_sweep(self, min_v: float, max_v: float, num_points: int,
                     compliance: str = None, settle_time: float = 0.01):
        """
        Run a voltage sweep and return (voltages, currents) arrays.

        Args:
            min_v: minimum voltage
            max_v: maximum voltage
            num_points: number of sweep points
            compliance: optional override for current compliance
            settle_time: delay between set and read (seconds)

        Returns:
            (voltages, currents) as numpy arrays
        """
        if compliance is not None:
            self.inst.write(f":SENS:CURR:PROT {compliance}")

        voltages = np.linspace(min_v, max_v, num_points)
        currents = np.zeros_like(voltages)

        for i, v in enumerate(voltages):
            self.inst.write(f"SOUR:VOLT:LEV {v}")
            time.sleep(settle_time)
            currents[i] = float(self.inst.query(":READ?"))
            print(f"Measured point: V = {v}, I = {currents[i]}")

        return voltages, currents

    def close(self, hold_voltage: float = 0.0):
        """Turn off output (optionally set a hold voltage first) and close."""
        self.inst.write(":OUTP OFF")
        self.inst.write(f":SOUR:VOLT:LEV {hold_voltage}")
        self.inst.write(':SENS:FUNC "CURR"')
        self.inst.write(":SENS:CURR:RANG:AUTO ON")
        self.inst.write(":OUTP ON")
        self.inst.close()
