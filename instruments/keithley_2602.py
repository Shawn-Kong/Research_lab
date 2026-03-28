"""
Keithley 2602 SourceMeter TSP driver.

Uses TSP (Test Script Processor) commands via VISA/GPIB.
Supports dual-channel (smua / smub) operation.
"""

import pyvisa


class Keithley2602:
    def __init__(self, gpib_address: int):
        """
        Open connection to Keithley 2602.

        Args:
            gpib_address: GPIB address (e.g. 4)
        """
        self.rm = pyvisa.ResourceManager()
        self.inst = self.rm.open_resource(f"GPIB0::{gpib_address}::INSTR")
        self.inst.timeout = 10000

        idn = self.inst.query("*IDN?")
        print(f"Keithley 2602 IDN: {idn.strip()}")

    def configure_smua(self, voltage: float = 0.0, current_limit: float = 0.04):
        """Configure SMUA as DC voltage source and turn output on."""
        self.inst.write("smua.reset()")
        self.inst.write("smua.source.func = smua.OUTPUT_DCVOLTS")
        self.inst.write(f"smua.source.levelv = {voltage}")
        self.inst.write(f"smua.source.limiti = {current_limit}")
        self.inst.write("smua.source.output = smua.OUTPUT_ON")

    def configure_smub(self, voltage: float = 0.0, current_limit: float = 0.04):
        """Configure SMUB as DC voltage source and turn output on."""
        self.inst.write("smub.reset()")
        self.inst.write("smub.source.func = smub.OUTPUT_DCVOLTS")
        self.inst.write(f"smub.source.levelv = {voltage}")
        self.inst.write(f"smub.source.limiti = {current_limit}")
        self.inst.write("smub.source.output = smub.OUTPUT_ON")

    def set_voltages(self, va: float, vb: float = None):
        """Set SMUA voltage. Optionally set SMUB voltage."""
        self.inst.write(f"smua.source.levelv = {va}")
        if vb is not None:
            self.inst.write(f"smub.source.levelv = {vb}")

    def read_currents(self):
        """Read currents from both channels. Returns (ia, ib)."""
        self.inst.write("print(smua.measure.i())")
        ia = float(self.inst.read())

        self.inst.write("print(smub.measure.i())")
        ib = float(self.inst.read())

        return ia, ib

    def close(self):
        """Turn off both outputs and close the connection."""
        self.inst.write("smua.source.output = smua.OUTPUT_OFF")
        self.inst.write("smub.source.output = smub.OUTPUT_OFF")
        self.inst.close()
