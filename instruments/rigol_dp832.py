"""
Rigol DP832 / DP832A programmable DC power supply SCPI driver.

All three channels (CH1, CH2, CH3) are supported.

Typical VISA addresses:
    USB:  "USB0::0x1AB1::0x0E11::DP8C152300001::INSTR"
    LAN:  "TCPIP0::192.168.1.5::inst0::INSTR"
    GPIB: "GPIB0::5::INSTR"
"""

import pyvisa


class RigolDP832:
    CHANNELS = ("CH1", "CH2", "CH3")

    def __init__(self, visa_addr: str):
        """
        Open connection to a Rigol DP832 or DP832A.

        Args:
            visa_addr: VISA resource string (USB, LAN, or GPIB)
        """
        self.rm = pyvisa.ResourceManager()
        self.inst = self.rm.open_resource(visa_addr)
        self.inst.timeout = 10000
        self.inst.write_termination = "\n"
        self.inst.read_termination = "\n"

        idn = self.inst.query("*IDN?").strip()
        print(f"Rigol DP832 IDN: {idn}")

    def set_channel(self, ch: str, voltage: float, current: float = 3.0):
        """
        Set output voltage and current limit on a channel.

        Args:
            ch:      "CH1", "CH2", or "CH3"
            voltage: output voltage in V
            current: current limit in A (default 3.0 A)
        """
        self.inst.write(f":APPL {ch},{voltage:.6f},{current:.3f}")

    def enable_output(self, ch: str, on: bool = True):
        """Enable or disable a channel's output."""
        state = "ON" if on else "OFF"
        self.inst.write(f":OUTP {ch},{state}")

    def measure_voltage(self, ch: str) -> float:
        """Return measured output voltage (V) for a channel."""
        return float(self.inst.query(f":MEAS:VOLT? {ch}").strip())

    def measure_current(self, ch: str) -> float:
        """Return measured output current (A) for a channel."""
        return float(self.inst.query(f":MEAS:CURR? {ch}").strip())

    def set_all_channels(self, voltages: dict, current: float = 3.0):
        """
        Set voltage on multiple channels at once.

        Args:
            voltages: dict mapping channel name to voltage, e.g.
                      {"CH1": 1.2, "CH2": 0.5, "CH3": 0.0}
            current:  current limit applied to all channels (A)
        """
        for ch, v in voltages.items():
            self.set_channel(ch, v, current)

    def enable_all_outputs(self, on: bool = True):
        """Enable or disable all three channel outputs."""
        for ch in self.CHANNELS:
            self.enable_output(ch, on)

    def close(self):
        """Disable all outputs and close the VISA connection."""
        self.enable_all_outputs(False)
        self.inst.close()
