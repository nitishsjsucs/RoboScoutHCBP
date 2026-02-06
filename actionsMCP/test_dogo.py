#!/usr/bin/env python3
"""Test script for robot dog actions."""

import time
from dogoMCP import do_sit_down, do_lie_down, do_love, do_greet, do_stand

def test_action(name: str, func, delay: float = 2.0):
    """Run an action and wait before the next one."""
    print(f"Testing: {name}...")
    result = func()
    print(f"  Result: {result}")
    time.sleep(delay)

if __name__ == "__main__":
    print("=== Robot Dog Action Test ===\n")
    
    # Test each action with a 2 second delay between
    # test_action("STAND", do_stand)
    # test_action("SIT DOWN", do_sit_down)
    # test_action("LIE DOWN", do_lie_down)
    test_action("LOVE/HEART", do_love)
    # test_action("GREET/SHAKE", do_greet)
    # test_action("STAND (reset)", do_stand)
    
    print("\n=== All tests complete ===")
