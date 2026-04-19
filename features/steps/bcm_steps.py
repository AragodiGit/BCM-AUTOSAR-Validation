"""
BCM BDD Step Definitions
Maps Gherkin steps to actual BCM ECU interactions

This is exactly like your JLR HIL test steps —
instead of XIL API talking to dSPACE,
we use our virtual CAN bus talking to BCM simulator!
"""

import time
from behave import given, when, then
from can_simulator.virtual_can_bus import VirtualCANBus
from can_simulator.bcm_ecu import (
    BCM_ECU,
    DOOR_LOCKED, DOOR_UNLOCKED,
    HORN_BEEP_ONCE, HORN_NO_BEEP,
    LIGHT_ON, LIGHT_OFF,
    WIPER_ON, WIPER_OFF,
    VTG_OPAQUE, VTG_CLEAR,
    CAN_ID_BCM_STATUS
)


# ── GIVEN steps ──────────────────────────────────────────────────

@given("the BCM ECU is powered on")
def step_ecu_power_on(context):
    """
    Initialise virtual CAN bus and BCM ECU.
    Equivalent to: powering on ECU on dSPACE HIL rig
    """
    context.bus = VirtualCANBus()
    context.bcm = BCM_ECU(context.bus)
    time.sleep(0.05)  # Wait for Init Runnable to complete
    print("\n[AUTOSAR] BCM ECU powered ON — Init Runnable executed")


@given("the vehicle is stationary with speed 0 kmh")
def step_vehicle_stationary(context):
    """Set initial vehicle speed to zero"""
    context.vehicle_speed = 0
    print("[AUTOSAR] Vehicle speed = 0 km/h")


@given("the vehicle speed is {speed:d} kmh")
def step_vehicle_speed(context, speed):
    """Set vehicle speed — used in unlock rejection test"""
    context.vehicle_speed = speed
    print(f"[AUTOSAR] Vehicle speed set to {speed} km/h")


@given("the door is currently LOCKED")
def step_door_locked(context):
    """Pre-condition: lock the door first"""
    context.bcm.inject_signal(
        lock_button=1,
        vehicle_speed=context.vehicle_speed
    )
    time.sleep(0.05)
    print("[AUTOSAR] Pre-condition: Door LOCKED")


@given("the ignition is ON")
def step_ignition_on(context):
    context.ignition = 1
    print("[AUTOSAR] Ignition ON")


@given("the ignition is OFF")
def step_ignition_off(context):
    context.ignition = 0
    print("[AUTOSAR] Ignition OFF")


@given("the VTG sunroof is currently CLEAR")
def step_vtg_clear(context):
    """Ensure VTG starts in CLEAR state"""
    # Default state is CLEAR — just confirm
    assert context.bcm.read_signal("VTG_Command") == VTG_CLEAR
    print("[AUTOSAR] VTG starting state: CLEAR")


# ── WHEN steps ───────────────────────────────────────────────────

@when("the door lock button is pressed")
def step_press_lock(context):
    """
    Inject door lock button signal via virtual CAN bus.
    Equivalent to: dSPACE HIL sending 5V to BCM GPIO pin!
    Signal path: CAN Frame → MCAL IO Driver → ECU Abstraction
                → Service Layer → RTE → Door Lock SWC R-Port
    """
    context.bus.clear_log()
    context.bcm.inject_signal(
        lock_button=1,
        vehicle_speed=getattr(context, "vehicle_speed", 0)
    )
    time.sleep(0.05)  # Wait for Runnable cycle (10ms + margin)
    print("[AUTOSAR] Stimulus: Door Lock button pressed")


@when("the door unlock button is pressed")
def step_press_unlock(context):
    """Inject door unlock button signal"""
    context.bus.clear_log()
    context.bcm.inject_signal(
        unlock_button=1,
        vehicle_speed=getattr(context, "vehicle_speed", 0)
    )
    time.sleep(0.05)
    print(f"[AUTOSAR] Stimulus: Door Unlock pressed (speed={getattr(context,'vehicle_speed',0)})")


@when("the wiper switch is turned ON")
def step_wiper_on(context):
    """Inject wiper switch signal"""
    context.bus.clear_log()
    context.bcm.inject_signal(
        wiper_switch=1,
        ignition=getattr(context, "ignition", 0),
        vehicle_speed=getattr(context, "vehicle_speed", 0)
    )
    time.sleep(0.05)
    print("[AUTOSAR] Stimulus: Wiper switch ON")


@when("the VTG switch is pressed")
def step_vtg_pressed(context):
    """Inject VTG switch signal"""
    context.bus.clear_log()
    context.bcm.inject_signal(vtg_switch=1)
    time.sleep(0.05)
    print("[AUTOSAR] Stimulus: VTG switch pressed")


# ── THEN steps ───────────────────────────────────────────────────

@then("the door status should be LOCKED")
def step_verify_locked(context):
    """
    Verify Door Lock SWC output via virtual CAN bus.
    Equivalent to: Python XIL API reading signal from ControlDesk!
    """
    actual = context.bcm.read_signal("DoorStatus")
    print(f"[AUTOSAR] Verify: DoorStatus = {actual} (expected {DOOR_LOCKED})")
    assert actual == DOOR_LOCKED, \
        f"FAIL: DoorStatus={actual} expected={DOOR_LOCKED} — SWC logic bug!"


@then("the door status should be UNLOCKED")
def step_verify_unlocked(context):
    actual = context.bcm.read_signal("DoorStatus")
    print(f"[AUTOSAR] Verify: DoorStatus = {actual} (expected {DOOR_UNLOCKED})")
    assert actual == DOOR_UNLOCKED, \
        f"FAIL: DoorStatus={actual} expected={DOOR_UNLOCKED}"


@then("the door status should remain LOCKED")
def step_verify_still_locked(context):
    """Safety check — door must not unlock while moving!"""
    actual = context.bcm.read_signal("DoorStatus")
    print(f"[AUTOSAR] Safety Verify: DoorStatus = {actual} (must stay LOCKED)")
    assert actual == DOOR_LOCKED, \
        f"CRITICAL FAIL: Door unlocked while vehicle moving! speed={context.vehicle_speed}"


@then("the horn should beep once")
def step_verify_horn_beep(context):
    actual = context.bcm.read_signal("HornCommand")
    print(f"[AUTOSAR] Verify: HornCommand = {actual} (expected {HORN_BEEP_ONCE})")
    assert actual == HORN_BEEP_ONCE, \
        f"FAIL: HornCommand={actual} expected={HORN_BEEP_ONCE}"


@then("the interior light should be OFF")
def step_verify_light_off(context):
    actual = context.bcm.read_signal("LightCommand")
    print(f"[AUTOSAR] Verify: LightCommand = {actual} (expected {LIGHT_OFF})")
    assert actual == LIGHT_OFF, \
        f"FAIL: LightCommand={actual} expected={LIGHT_OFF}"


@then("the interior light should be ON")
def step_verify_light_on(context):
    actual = context.bcm.read_signal("LightCommand")
    print(f"[AUTOSAR] Verify: LightCommand = {actual} (expected {LIGHT_ON})")
    assert actual == LIGHT_ON, \
        f"FAIL: LightCommand={actual} expected={LIGHT_ON}"


@then("the wiper should be ON")
def step_verify_wiper_on(context):
    actual = context.bcm.read_signal("WiperCommand")
    print(f"[AUTOSAR] Verify: WiperCommand = {actual} (expected {WIPER_ON})")
    assert actual == WIPER_ON, \
        f"FAIL: WiperCommand={actual} expected={WIPER_ON}"


@then("the wiper should be OFF")
def step_verify_wiper_off(context):
    actual = context.bcm.read_signal("WiperCommand")
    print(f"[AUTOSAR] Verify: WiperCommand = {actual} (expected {WIPER_OFF})")
    assert actual == WIPER_OFF, \
        f"FAIL: WiperCommand={actual} expected={WIPER_OFF}"


@then("the VTG status should be OPAQUE")
def step_verify_vtg_opaque(context):
    actual = context.bcm.read_signal("VTG_Command")
    print(f"[AUTOSAR] Verify: VTG_Command = {actual} (expected {VTG_OPAQUE})")
    assert actual == VTG_OPAQUE, \
        f"FAIL: VTG_Command={actual} expected={VTG_OPAQUE}"


@then("a CAN frame with ID 0x3A1 should be on the bus")
def step_verify_can_frame(context):
    """
    Verify CAN Frame was transmitted on virtual bus.
    Equivalent to: checking CANoe trace for CAN ID 0x3A1!
    """
    frame_log = context.bus.get_frame_log()
    can_ids = [f.can_id for f in frame_log]
    print(f"[AUTOSAR] CAN Bus trace: {[hex(i) for i in can_ids]}")
    assert CAN_ID_BCM_STATUS in can_ids, \
        f"FAIL: CAN ID 0x3A1 not found in bus trace! Found: {[hex(i) for i in can_ids]}"
    print("[AUTOSAR] CAN Frame 0x3A1 confirmed on virtual bus — like CANoe trace!")