"""
Virtual CAN Bus — Simulates AUTOSAR COM Stack
Signal → PDU → CAN Frame → Virtual Bus
This replaces real dSPACE HIL for PC testing
"""

import time
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from colorama import Fore, Style, init

init(autoreset=True)

# ── CAN Frame (what you see in CANoe every day!) ─────────────────
@dataclass
class CANFrame:
    can_id: int          # CAN ID e.g. 0x3A1
    dlc: int             # Data Length Code e.g. 4
    data: bytes          # Raw data bytes
    timestamp: float = field(default_factory=time.time)

    def __str__(self):
        return (f"CAN Frame | ID: {hex(self.can_id)} | "
                f"DLC: {self.dlc} | "
                f"Data: {self.data.hex().upper()}")

# ── PDU (tiffin box holding signals) ─────────────────────────────
@dataclass  
class PDU:
    name: str            # e.g. BCM_Status_PDU
    can_id: int          # which CAN ID this PDU uses
    signals: Dict        # signal name → value

    def pack_to_frame(self) -> CANFrame:
        """Pack PDU signals into CAN Frame — COM module job!"""
        data = bytearray(8)
        # Simple packing — each signal takes one byte
        signal_list = list(self.signals.items())
        for i, (name, value) in enumerate(signal_list[:8]):
            data[i] = int(value) & 0xFF
        return CANFrame(
            can_id=self.can_id,
            dlc=len(signal_list),
            data=bytes(data)
        )

# ── Virtual CAN Bus ───────────────────────────────────────────────
class VirtualCANBus:
    """
    Simulates the CAN bus that connects all ECUs.
    All ECUs subscribe to specific CAN IDs.
    When a frame is sent — only matching subscribers receive it.
    This is CAN Acceptance Filtering!
    """

    def __init__(self):
        self._subscribers: Dict[int, List] = {}  # CAN ID → callbacks
        self._frame_log: List[CANFrame] = []
        self._lock = threading.Lock()
        print(Fore.CYAN + "Virtual CAN Bus initialised — all ECUs can now communicate!")

    def subscribe(self, can_id: int, callback):
        """ECU registers which CAN IDs it wants to receive"""
        with self._lock:
            if can_id not in self._subscribers:
                self._subscribers[can_id] = []
            self._subscribers[can_id].append(callback)

    def send(self, frame: CANFrame):
        """Send CAN Frame — synchronous delivery"""
        self._frame_log.append(frame)
        print(Fore.YELLOW + f"TX → {frame}")

        if frame.can_id in self._subscribers:
            for callback in self._subscribers[frame.can_id]:
                callback(frame)
        else:
            print(Fore.RED + f"No subscriber for {hex(frame.can_id)}")
            
    def get_frame_log(self) -> List[CANFrame]:
        """Returns all frames sent on bus — like CANoe trace!"""
        return self._frame_log.copy()

    def clear_log(self):
        with self._lock:
            self._frame_log.clear()