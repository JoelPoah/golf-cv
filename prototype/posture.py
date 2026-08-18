"""
posture.py — address (setup) posture check for the swing-coach prototype.

Highlights when a golfer's *setup* posture is off, from body pose alone. Setup is
the highest-value, lowest-difficulty posture win: it's mostly settable before the
swing even starts, so it's the natural first thing to teach and it's genuinely
real-time-feasible (unlike mid-swing ball tracking).

Each check is a geometric measurement + a green/amber/red tolerance band, and every
result carries a confidence flag so we can say "can't see clearly" instead of
raising a false flag. See ../docs/posture-feedback.md for the design rationale.

Coordinates are MediaPipe-normalized (x,y in 0..1, y grows downward).
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

NOSE = 0
L_SHOULDER, R_SHOULDER = 11, 12
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28

GREEN, AMBER, RED = "green", "amber", "red"


@dataclass
class PostureCheck:
    name: str
    value: float          # measured value (degrees or ratio)
    unit: str
    band: str             # green / amber / red / unknown
    cue: str              # what to do about it (direction included)
    confident: bool


def _mid(lms: np.ndarray, a: int, b: int) -> np.ndarray:
    return (lms[a, :2] + lms[b, :2]) / 2.0


def _visible(lms: np.ndarray, idxs: list[int], thresh: float = 0.5) -> bool:
    return all(lms[i, 3] >= thresh for i in idxs)


def _angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Interior angle at b (degrees) for points a-b-c."""
    ba, bc = a - b, c - b
    denom = (np.linalg.norm(ba) * np.linalg.norm(bc)) or 1e-9
    cosang = float(np.clip(np.dot(ba, bc) / denom, -1.0, 1.0))
    return float(np.degrees(np.arccos(cosang)))


def _tilt_from_vertical(top: np.ndarray, bottom: np.ndarray) -> float:
    """Degrees the top->bottom segment leans away from vertical."""
    v = top - bottom
    return float(np.degrees(np.arctan2(abs(v[0]), abs(v[1]) + 1e-9)))


def _band(value: float, green: tuple[float, float], amber: tuple[float, float]) -> str:
    lo_g, hi_g = green
    lo_a, hi_a = amber
    if lo_g <= value <= hi_g:
        return GREEN
    if lo_a <= value <= hi_a:
        return AMBER
    return RED


def check_spine_tilt(lms: np.ndarray, lead: str) -> PostureCheck:
    idxs = [L_SHOULDER, R_SHOULDER, L_HIP, R_HIP]
    confident = _visible(lms, idxs)
    sh, hp = _mid(lms, L_SHOULDER, R_SHOULDER), _mid(lms, L_HIP, R_HIP)
    tilt = _tilt_from_vertical(sh, hp)  # forward bend from the hips
    band = _band(tilt, green=(20, 40), amber=(12, 50)) if confident else "unknown"
    if band == RED and tilt < 12:
        cue = "You're standing too upright — bend forward from the hips more."
    elif band == RED:
        cue = "You're bent over too much — stand a little taller from the hips."
    elif band == AMBER:
        cue = "Spine tilt is borderline — small adjustment toward a ~30° hip bend."
    else:
        cue = "Good forward tilt from the hips."
    return PostureCheck("Spine tilt (hip hinge)", round(tilt, 1), "deg", band, cue, confident)


def check_knee_flex(lms: np.ndarray, lead: str) -> PostureCheck:
    hip, knee, ankle = (L_HIP, L_KNEE, L_ANKLE)
    confident = _visible(lms, [hip, knee, ankle])
    ang = _angle(lms[hip, :2], lms[knee, :2], lms[ankle, :2])  # 180 = straight
    flex = 180 - ang
    band = _band(flex, green=(15, 30), amber=(8, 40)) if confident else "unknown"
    if band == RED and flex < 8:
        cue = "Legs are too straight — add athletic knee flex."
    elif band == RED:
        cue = "Too much knee bend / squat — stand up slightly."
    elif band == AMBER:
        cue = "Knee flex is borderline — aim for a light athletic bend."
    else:
        cue = "Athletic knee flex looks good."
    return PostureCheck("Knee flex", round(flex, 1), "deg", band, cue, confident)


def check_stance_width(lms: np.ndarray, lead: str) -> PostureCheck:
    confident = _visible(lms, [L_ANKLE, R_ANKLE, L_SHOULDER, R_SHOULDER])
    ankle_w = abs(lms[L_ANKLE, 0] - lms[R_ANKLE, 0])
    shoulder_w = abs(lms[L_SHOULDER, 0] - lms[R_SHOULDER, 0]) or 1e-6
    ratio = ankle_w / shoulder_w
    band = _band(ratio, green=(0.9, 1.4), amber=(0.7, 1.7)) if confident else "unknown"
    if band == RED and ratio < 0.7:
        cue = "Stance is narrow — widen to about shoulder width for a mid iron."
    elif band == RED:
        cue = "Stance is very wide — narrow toward shoulder width."
    elif band == AMBER:
        cue = "Stance width is borderline — around shoulder width is the target."
    else:
        cue = "Stance width looks good."
    return PostureCheck("Stance width (ankles / shoulders)", round(ratio, 2), "x", band, cue, confident)


def check_address_posture(lms: np.ndarray, lead: str, view: str) -> list[PostureCheck]:
    """
    Run the setup checks that the given camera view can actually see.
    down-the-line sees spine tilt & knee flex; face-on sees stance width & knee flex.
    """
    checks: list[PostureCheck] = []
    if view == "down-the-line":
        checks += [check_spine_tilt(lms, lead), check_knee_flex(lms, lead)]
    else:  # face-on
        checks += [check_stance_width(lms, lead), check_knee_flex(lms, lead)]
    return checks


def ghost_spine_line(lms: np.ndarray, w: int, h: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """Pixel endpoints of the user's shoulder-mid -> hip-mid spine line (for overlay)."""
    sh = _mid(lms, L_SHOULDER, R_SHOULDER)
    hp = _mid(lms, L_HIP, R_HIP)
    return (int(sh[0] * w), int(sh[1] * h)), (int(hp[0] * w), int(hp[1] * h))
