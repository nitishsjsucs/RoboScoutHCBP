import subprocess
from fastmcp import FastMCP

# Initialize MCP server for RoboDogo controls
mcp = FastMCP("RoboDogo Controller")


# === Core helpers ===
def _adb(cmd_parts: list[str], serial: str | None = None) -> None:
    """Execute ADB command with optional device serial."""
    cmd = ["adb"]
    if serial:
        cmd += ["-s", serial]
    cmd += cmd_parts
    subprocess.run(cmd, check=True)


def _tap(x: int, y: int, serial: str | None = None) -> None:
    """Tap at specific screen coordinates."""
    _adb(["shell", "input", "tap", str(x), str(y)], serial)


# Tab positions
_MODE_TAB = (446, 323)    # Mode tab (left of Action)
_ACTION_TAB = (633, 323)  # Action tab from bounds [540,261][727,386]


def _tap_mode_tab(serial: str | None = None) -> None:
    """Select the 'Mode' tab."""
    _tap(*_MODE_TAB, serial)


def _tap_action_tab(serial: str | None = None) -> None:
    """Select the 'Action' tab."""
    _tap(*_ACTION_TAB, serial)


# === Action tiles (centers from your dump) ===
# Row 1
_STAND         = (174,  555)  # [52,451][296,659] - DAMPING/Stand
_SIT_DOWN      = (662,  555)  # [540,451][784,659]
_LOVE          = (906,  555)  # [784,451][1028,659] - POSE/Heart

# Row 2
_LIE_DOWN      = (174,  815)  # [52,711][296,919]
_GREET         = (662,  815)  # [540,711][784,919] - CLASSIC/Shake hands


def _tap_with_tab(pt: tuple[int, int], *, tab: str = "mode", serial: str | None = None) -> None:
    """Tap a point after switching to the specified tab."""
    if tab == "action":
        _tap_action_tab(serial)
    elif tab == "mode":
        _tap_mode_tab(serial)
    _tap(*pt, serial)


# === Core action functions (can be called directly) ===
def do_sit_down(serial: str | None = None) -> dict:
    """Command robot dog to SIT DOWN (Mode tab)."""
    _tap_with_tab(_SIT_DOWN, tab="mode", serial=serial)
    return {"action": "sit_down", "position": _SIT_DOWN}


def do_lie_down(serial: str | None = None) -> dict:
    """Command robot dog to LIE DOWN (Mode tab)."""
    _tap_with_tab(_LIE_DOWN, tab="mode", serial=serial)
    return {"action": "lie_down", "position": _LIE_DOWN}


def do_love(serial: str | None = None) -> dict:
    """Command robot dog to show LOVE/HEART gesture (Mode tab)."""
    _tap_with_tab(_LOVE, tab="mode", serial=serial)
    return {"action": "love", "position": _LOVE}


def do_greet(serial: str | None = None) -> dict:
    """Command robot dog to GREET/SHAKE HANDS (Action tab)."""
    _tap_with_tab(_GREET, tab="action", serial=serial)
    return {"action": "greet", "position": _GREET}


def do_stand(serial: str | None = None) -> dict:
    """Command robot dog to STAND up (Mode tab)."""
    _tap_with_tab(_STAND, tab="mode", serial=serial)
    return {"action": "stand", "position": _STAND}


# === MCP Tools (wrappers for MCP server) ===
@mcp.tool
def sit_down(serial: str | None = None) -> dict:
    """Command robot dog to SIT DOWN."""
    return do_sit_down(serial)


@mcp.tool
def lie_down(serial: str | None = None) -> dict:
    """Command robot dog to LIE DOWN."""
    return do_lie_down(serial)


@mcp.tool
def love(serial: str | None = None) -> dict:
    """Command robot dog to show LOVE/HEART gesture."""
    return do_love(serial)


@mcp.tool
def greet(serial: str | None = None) -> dict:
    """Command robot dog to GREET/SHAKE HANDS."""
    return do_greet(serial)


@mcp.tool
def stand(serial: str | None = None) -> dict:
    """Command robot dog to STAND up."""
    return do_stand(serial)


# Run the MCP server
if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8001)