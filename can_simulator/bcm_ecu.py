"""
BCM ECU Simulator — Simulates AUTOSAR SWC behaviour
Simplified threading for BDD test compatibility
"""

import time
from colorama import Fore, init
from can_simulator.virtual_can_bus import VirtualCANBus, CANFrame, PDU

init(autoreset=True)

CAN_ID_BCM_INPUT    = 0x100
CAN_ID_BCM_STATUS   = 0x3A1
CAN_ID_BCM_COMMAND  = 0x3A2

DOOR_LOCKED         = 0x01
DOOR_UNLOCKED       = 0x00
HORN_BEEP_ONCE      = 0x01
HORN_NO_BEEP        = 0x00
LIGHT_ON            = 0x01
LIGHT_OFF           = 0x00
WIPER_ON            = 0x01
WIPER_OFF           = 0x00
VTG_OPAQUE          = 0x01
VTG_CLEAR           = 0x00


class BCM_ECU:
    def __init__(self, can_bus: VirtualCANBus):
        self.bus = can_bus
        self._running = True

        # ECU internal state
        self.door_status    = DOOR_UNLOCKED
        self.horn_command   = HORN_NO_BEEP
        self.light_command  = LIGHT_OFF
        self.wiper_command  = WIPER_OFF
        self.vtg_command    = VTG_CLEAR
        self.vehicle_speed  = 0
        self.ignition_on    = False

        # Subscribe to input CAN ID
        self.bus.subscribe(CAN_ID_BCM_INPUT, self._on_input_received)

        print(Fore.GREEN + "BCM ECU powered ON — AUTOSAR OS running!")
        print(Fore.GREEN + "Periodic Runnable started — 10ms cycle!")

    def _on_input_received(self, frame: CANFrame):
        """
        Simulates AUTOSAR signal flow:
        MCAL → ECU Abstraction → Service Layer → RTE → SWC
        """
        print(Fore.CYAN + f"RX ← {frame}")

        data = frame.data
        lock_button   = data[0]
        unlock_button = data[1]
        wiper_switch  = data[2]
        vtg_switch    = data[3]
        vehicle_speed = data[4]
        ignition      = data[5]

        # Update state
        self.vehicle_speed = vehicle_speed
        self.ignition_on   = bool(ignition)

        # Run SWC Runnables
        self._door_lock_swc(lock_button, unlock_button)
        self._wiper_swc(wiper_switch)
        self._vtg_swc(vtg_switch)

        # Send output CAN frame
        self._send_status()

    def _door_lock_swc(self, lock_btn, unlock_btn):
        print(Fore.MAGENTA + "▸ Door Lock SWC Runnable executing...")
        if lock_btn == 1:
            self.door_status   = DOOR_LOCKED
            self.horn_command  = HORN_BEEP_ONCE
            self.light_command = LIGHT_OFF
            print(Fore.GREEN + "  SWC Decision: LOCKED → Horn=BEEP, Light=OFF")
        elif unlock_btn == 1:
            if self.vehicle_speed == 0:
                self.door_status   = DOOR_UNLOCKED
                self.horn_command  = HORN_NO_BEEP
                self.light_command = LIGHT_ON
                print(Fore.GREEN + "  SWC Decision: UNLOCKED → Light=ON")
            else:
                print(Fore.RED + f"  SWC Decision: UNLOCK REJECTED — speed={self.vehicle_speed}!")
        elif self.horn_command == HORN_BEEP_ONCE:
            self.horn_command = HORN_NO_BEEP

    def _wiper_swc(self, wiper_switch):
        print(Fore.MAGENTA + "▸ Wiper SWC Runnable executing...")
        if wiper_switch == 1 and self.ignition_on:
            self.wiper_command = WIPER_ON
            print(Fore.GREEN + "  Wiper SWC: WIPER=ON")
        else:
            self.wiper_command = WIPER_OFF

    def _vtg_swc(self, vtg_switch):
        print(Fore.MAGENTA + "▸ VTG SWC Runnable executing...")
        if vtg_switch == 1:
            self.vtg_command = VTG_OPAQUE if self.vtg_command == VTG_CLEAR else VTG_CLEAR
            state = "OPAQUE" if self.vtg_command == VTG_OPAQUE else "CLEAR"
            print(Fore.GREEN + f"  VTG SWC: {state}")

    def _send_status(self):
        """Pack signals into PDU and send CAN Frame"""
        pdu = PDU(
            name="BCM_Status_PDU",
            can_id=CAN_ID_BCM_STATUS,
            signals={
                "DoorStatus":   self.door_status,
                "HornCommand":  self.horn_command,
                "LightCommand": self.light_command,
                "WiperCommand": self.wiper_command,
                "VTG_Command":  self.vtg_command,
            }
        )
        frame = pdu.pack_to_frame()
        self.bus.send(frame)

    def read_signal(self, signal_name: str):
        """Read current ECU signal — like XIL API on dSPACE HIL!"""
        return {
            "DoorStatus":   self.door_status,
            "HornCommand":  self.horn_command,
            "LightCommand": self.light_command,
            "WiperCommand": self.wiper_command,
            "VTG_Command":  self.vtg_command,
        }.get(signal_name)

    def inject_signal(self, **signals):
        """
        Inject input signals — like dSPACE HIL stimulating ECU!
        Directly processes without threading issues.
        """
        data = bytearray(8)
        data[0] = signals.get("lock_button",   0)
        data[1] = signals.get("unlock_button", 0)
        data[2] = signals.get("wiper_switch",  0)
        data[3] = signals.get("vtg_switch",    0)
        data[4] = signals.get("vehicle_speed", 0)
        data[5] = signals.get("ignition",      0)

        frame = CANFrame(
            can_id=CAN_ID_BCM_INPUT,
            dlc=6,
            data=bytes(data)
        )
        self.bus.send(frame)

    def power_off(self):
        self._running = False
        print(Fore.RED + "BCM ECU powered OFF!")