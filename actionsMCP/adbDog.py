import math
import subprocess

def joystick_move(angle_deg: float,
                 duration_s: float,
                 *,
                 serial: str | None = None,
                 bounds: tuple[int, int, int, int] = (211, 1526, 869, 2184),
                 radius_ratio: float = 0.60,
                 ramp_ms: int = 120):

    l, t, r, b = bounds
    width, height = r - l, b - t
    if width <= 0 or height <= 0:
        raise ValueError("Invalid joystick bounds.")
    hold_ms = max(50, int(duration_s * 1000))

    cx = l + width // 2
    cy = t + height // 2

    max_radius = min(width, height) / 2
    radius = max(1, int(max_radius * float(radius_ratio)))

    rad = math.radians(angle_deg % 360)
    dx = radius * math.sin(rad)
    dy = -radius * math.cos(rad)

    x2 = int(round(cx + dx))
    y2 = int(round(cy + dy))

    # Build as TWO separate adb calls to avoid quoting/sh issues entirely
    cmd1 = ["adb"]
    cmd2 = ["adb"]
    if serial:
        cmd1 += ["-s", serial]
        cmd2 += ["-s", serial]

    cmd1 += ["shell", "input", "swipe", str(cx), str(cy), str(x2), str(y2), str(int(ramp_ms))]
    cmd2 += ["shell", "input", "swipe", str(x2), str(y2), str(x2), str(y2), str(int(hold_ms))]

    subprocess.run(cmd1, check=True)
    subprocess.run(cmd2, check=True)

    return {"center": (cx, cy), "target": (x2, y2), "hold_ms": hold_ms}

# Examples:
# Forward for 2 seconds
# joystick_move(0, 2.0)

# Strafe right for 1.2 seconds
# joystick_move(90, 1.2)

# Back-left (225°) for 0.8 seconds on a specific device serial
# joystick_move(225, 0.8, serial="emulator-5554")

joystick_move(180, 2.0, bounds=(1733, 679, 2133, 1079))