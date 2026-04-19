# features/environment.py

def before_scenario(context, scenario):
    context.vehicle_speed = 0
    context.ignition = 0

def after_scenario(context, scenario):
    if hasattr(context, 'bcm'):
        context.bcm.power_off()
        context.bcm._running = False