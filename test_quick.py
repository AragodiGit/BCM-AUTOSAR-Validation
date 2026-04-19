from can_simulator.virtual_can_bus import VirtualCANBus
from can_simulator.bcm_ecu import BCM_ECU
import time

bus = VirtualCANBus()
bcm = BCM_ECU(bus)
time.sleep(0.1)

print("\n" + "="*50)
print("STIMULUS: Pressing door lock button...")
print("="*50)
bcm.inject_signal(lock_button=1, vehicle_speed=0)
time.sleep(0.1)

print("\n" + "="*50)
print("READING BCM OUTPUT SIGNALS:")
print("="*50)
print(f"Door Status:   {bcm.read_signal('DoorStatus')}  (1=LOCKED, 0=UNLOCKED)")
print(f"Horn Command:  {bcm.read_signal('HornCommand')} (1=BEEP, 0=NO BEEP)")
print(f"Light Command: {bcm.read_signal('LightCommand')} (1=ON, 0=OFF)")

print("\n" + "="*50)
print("CAN FRAME LOG (like your CANoe trace!):")
print("="*50)
for frame in bus.get_frame_log():
    print(f"  {frame}")

bcm.power_off()