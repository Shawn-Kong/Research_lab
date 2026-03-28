"""
XDAC multi-channel DAC driver.

Communicates over ZeroMQ REQ-REP. The XDAC uses plain-text SCPI-like commands.
Connection is opened in __init__ and closed explicitly with close().
"""

import zmq

# --- Default connection parameters ---
DEFAULT_IP   = "169.254.176.95"
DEFAULT_PORT = "5555"
DEFAULT_KEY  = "USUCSB8c001"

# Voltage range codes (SETR command) — only 4–7 are valid per XDAC docs
RANGE_CODES = {
    "±2.5V":  4,
    "±5V":    5,
    "±10V":   6,
    "±16V":   7,
}


class XDAC:
    def __init__(
        self,
        ip: str = DEFAULT_IP,
        port: str = DEFAULT_PORT,
        key: str = DEFAULT_KEY,
        timeout_ms: int = 5000,
    ):
        """
        Open a ZeroMQ connection to the XDAC and unlock it.

        Args:
            ip:         IP address shown on the XDAC screen.
            port:       TCP port (default 5555).
            key:        Device authentication key.
            timeout_ms: Receive timeout in milliseconds.
        """
        self._addr       = f"tcp://{ip}:{port}"
        self._timeout_ms = timeout_ms
        self._context    = zmq.Context()
        self._socket     = self._context.socket(zmq.REQ)
        self._socket.setsockopt(zmq.RCVTIMEO, timeout_ms)
        self._socket.setsockopt(zmq.LINGER, 0)   # discard pending msgs on close

        print(f"Connecting to {self._addr} ...")
        self._socket.connect(self._addr)

        reply = self._send(f"GETINFO:{key}")
        # if reply is None:
        #     self._socket.close()
        #     self._context.term()
        #     raise ConnectionError(
        #         f"XDAC at {addr} did not respond to GETINFO. "
        #         "Check that the device is powered on and the IP/port are correct."
        #     )
        print(f"XDAC info: {reply}")

    # ------------------------------------------------------------------
    # Low-level transport
    # ------------------------------------------------------------------

    def _reset_socket(self) -> None:
        """Close and recreate the REQ socket to recover from a timeout."""
        self._socket.close()
        self._socket = self._context.socket(zmq.REQ)
        self._socket.setsockopt(zmq.RCVTIMEO, self._timeout_ms)
        self._socket.setsockopt(zmq.LINGER, 0)
        self._socket.connect(self._addr)

    def _send(self, command: str) -> str | None:
        """Send a raw SCPI command and return the reply string (or None on timeout)."""
        self._socket.send_string(command)
        try:
            reply = self._socket.recv_string()
            return reply
        except zmq.error.Again:
            print(f"Timeout waiting for reply to: {command}")
            # REQ socket is stuck in "awaiting reply" state after a timeout;
            # recreate it so subsequent sends work correctly.
            self._reset_socket()
            return None

    # ------------------------------------------------------------------
    # Channel configuration
    # ------------------------------------------------------------------

    def set_range(self, channel: int, range_code: int) -> str | None:
        """
        Set the voltage range for a channel.

        Args:
            channel:    Channel number (1-based).
            range_code: Integer code 4-7 (see RANGE_CODES dict).
        """
        return self._send(f"SETR:{channel}:{range_code}")

    def set_current_limit(self, channel: int, current_mA: float) -> str | None:
        """
        Set the current compliance limit for a channel.

        Args:
            channel:    Channel number (1-based).
            current_mA: Current limit in milliamps.
        """
        return self._send(f"SETC:{channel}:{int(current_mA)}")

    def set_voltage(self, channel: int, voltage_V: float) -> str | None:
        """
        Set the output voltage for a channel.

        Args:
            channel:   Channel number (1-based).
            voltage_V: Target voltage in volts.
        """
        return self._send(f"SETV:{channel}:{voltage_V}")

    def zero_channel(self, channel: int) -> str | None:
        """Instantly ramp channel output to 0 V."""
        return self._send(f"ZERO:{channel}")

    # ------------------------------------------------------------------
    # Measurement
    # ------------------------------------------------------------------

    def measure_voltage(self, channel: int) -> str | None:
        """Read back the output voltage of a channel."""
        return self._send(f"MEASV:{channel}")

    def measure_current(self, channel: int) -> str | None:
        """Read back the output current of a channel."""
        return self._send(f"MEASC:{channel}")

    # ------------------------------------------------------------------
    # Device control
    # ------------------------------------------------------------------

    def lock(self) -> str | None:
        """Lock the front panel (outputs remain active)."""
        return self._send("LOCK")

    def close(self) -> None:
        """Close the ZeroMQ socket and terminate the context."""
        self._socket.close()
        self._context.term()
        print("XDAC connection closed.")
