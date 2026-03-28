"""
EXFO T100S-HP tunable laser source GPIB driver.
"""

import time


def parse_freq_ghz(resp: str) -> float:
    """Parse frequency response from TLS (handles 'F=xxx' format)."""
    resp = resp.strip()
    if "=" in resp:
        return float(resp.split("=", 1)[1])
    return float(resp)


def wait_opc(tls, timeout_s: float = 10.0, poll_s: float = 0.05):
    """
    Wait for TLS operation complete using GPIB serial poll (bit 0).
    """
    t0 = time.time()
    while True:
        stb = tls.read_stb()
        if stb & 0x01:
            return
        if time.time() - t0 > timeout_s:
            raise TimeoutError("TLS OPC (bit0) did not become 1 within timeout.")
        time.sleep(poll_s)


def setup_wavelength(tls, wavelength_nm: float = 1290.0, power_dbm: float = 13.0):
    """Enable laser output and set wavelength and power."""
    tls.write("ENABLE")
    tls.write(f"L={wavelength_nm:.3f}")
    tls.write(f"P={power_dbm:.2f}")
    wait_opc(tls)


def step_plus_15ghz(tls, step_ghz: float = 15.0):
    """
    Step TLS frequency by +step_ghz.

    Returns:
        (freq_before_ghz, freq_after_ghz)
    """
    f_before = parse_freq_ghz(tls.query("F?"))
    f_after = f_before + step_ghz
    tls.write(f"F={f_after:.1f}")
    wait_opc(tls)
    return f_before, f_after
