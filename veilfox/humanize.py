"""
Human-like cursor movement simulation.

Implements bezier-curve mouse paths with easing, overshoot, and micro-jitter
to mimic real human mouse behavior. This runs in Python (the browser-side
C++ HumanCursor is handled separately by the patched binary).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Tuple


Point = Tuple[float, float]


@dataclass
class HumanCursorConfig:
    """Configuration for human cursor behavior."""

    speed: float = 800.0          # pixels per second (average)
    bezier_points: int = 25       # sampling points along the curve
    overshoot_chance: float = 0.3 # probability of overshooting
    overshoot_distance: int = 15  # max overshoot in pixels
    jitter_max: float = 2.0       # max random jitter in pixels
    ease_function: str = "ease_out_cubic"


def _ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def _ease_in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4 * t ** 3
    return 1 - (-2 * t + 2) ** 3 / 2


_EASE_FUNCTIONS = {
    "ease_out_cubic": _ease_out_cubic,
    "ease_in_out_cubic": _ease_in_out_cubic,
    "linear": lambda t: t,
}


def _cubic_bezier(p0: Point, p1: Point, p2: Point, p3: Point, t: float) -> Point:
    """Evaluate a cubic bezier curve at parameter t."""
    u = 1 - t
    x = (u**3 * p0[0] + 3 * u**2 * t * p1[0] +
         3 * u * t**2 * p2[0] + t**3 * p3[0])
    y = (u**3 * p0[1] + 3 * u**2 * t * p1[1] +
         3 * u * t**2 * p2[1] + t**3 * p3[1])
    return (x, y)


def generate_path(
    start: Point,
    end: Point,
    config: HumanCursorConfig = HumanCursorConfig(),
    rng: random.Random = None,
) -> List[Point]:
    """Generate a list of points forming a human-like mouse path.

    Parameters
    ----------
    start : (x, y)
        Starting position.
    end : (x, y)
        Target position.
    config : HumanCursorConfig
        Behavior parameters.
    rng : random.Random, optional
        Random number generator (for reproducible paths).

    Returns
    -------
    list of (x, y)
        Ordered path points to move the mouse through.
    """
    if rng is None:
        rng = random.Random()

    # Generate 2 random control points for the bezier curve
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    distance = math.sqrt(dx**2 + dy**2)

    # Control points offset perpendicular to the path
    perp_x = -dy / distance if distance > 0 else 0
    perp_y = dx / distance if distance > 0 else 0

    offset1 = rng.uniform(-distance * 0.3, distance * 0.3)
    offset2 = rng.uniform(-distance * 0.2, distance * 0.2)

    ctrl1 = (
        start[0] + dx * 0.3 + perp_x * offset1,
        start[1] + dy * 0.3 + perp_y * offset1,
    )
    ctrl2 = (
        start[0] + dx * 0.7 + perp_x * offset2,
        start[1] + dy * 0.7 + perp_y * offset2,
    )

    # Sample the bezier curve
    ease = _EASE_FUNCTIONS.get(config.ease_function, _ease_out_cubic)
    points: List[Point] = []

    n = config.bezier_points
    for i in range(n + 1):
        t = i / n
        eased_t = ease(t)
        x, y = _cubic_bezier(start, ctrl1, ctrl2, end, eased_t)
        # Add micro-jitter
        x += rng.uniform(-config.jitter_max, config.jitter_max)
        y += rng.uniform(-config.jitter_max, config.jitter_max)
        points.append((round(x), round(y)))

    # Overshoot
    if rng.random() < config.overshoot_chance:
        overshoot = rng.uniform(5, config.overshoot_distance)
        ox = end[0] + dx / distance * overshoot if distance > 0 else end[0]
        oy = end[1] + dy / distance * overshoot if distance > 0 else end[1]
        points.append((round(ox), round(oy)))
        # Come back to the actual end
        points.append((round(end[0]), round(end[1])))
    else:
        # Ensure we end exactly at the target
        points.append((round(end[0]), round(end[1])))

    return points


def generate_click_sequence(
    target: Point,
    config: HumanCursorConfig = HumanCursorConfig(),
    rng: random.Random = None,
) -> Tuple[List[Point], float]:
    """Generate a mouse path to a target plus a click hold duration.

    Returns
    -------
    (path, hold_duration)
        Path points and the time to hold the mouse button (seconds).
    """
    if rng is None:
        rng = random.Random()

    # Start from a random nearby position
    start = (
        target[0] + rng.randint(-200, 200),
        target[1] + rng.randint(-200, 200),
    )
    path = generate_path(start, target, config, rng)
    hold_duration = rng.uniform(0.05, 0.15)  # Realistic click hold
    return path, hold_duration


def generate_scroll_path(
    current_y: float,
    target_y: float,
    steps: int = 20,
    rng: random.Random = None,
) -> List[float]:
    """Generate a list of scroll positions simulating human scrolling.

    Uses an ease-in-out acceleration model: slow start → fast middle → slow end.
    """
    if rng is None:
        rng = random.Random()

    positions: List[float] = []
    distance = target_y - current_y

    for i in range(steps + 1):
        progress = i / steps
        eased = _ease_in_out_cubic(progress)
        y = current_y + distance * eased
        # Add slight randomness
        y += rng.uniform(-2, 2)
        positions.append(y)

    positions.append(target_y)  # End exactly
    return positions
