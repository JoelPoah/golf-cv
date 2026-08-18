"""
swing_coach.py — a minimal, honest computer-vision golf-swing coaching prototype.

This is the "lab", not the product: the fastest way to validate the CV +
feedback logic on real swing videos before porting anything to mobile. It runs
Google MediaPipe Pose over a swing video, detects the key swing events from body
pose alone (no ball, no launch data), derives a few high-value, teachable
signals, and prints prioritized, plain-language coaching.

What it does:
  - Extracts a body skeleton per frame.
  - Detects address / top-of-backswing / impact from the lead-hand path.
  - Computes tempo (backswing:downswing ratio; pros are ~3:1).
  - Estimates head/lower-body lateral stability (sway).
  - Runs a few heuristic fault checks and ranks the feedback.
  - Optionally writes an annotated replay video with the skeleton drawn.

What it deliberately does NOT do:
  - No ball speed / launch / spin / simulator (that's the hard camera-only
    problem; see ../docs/research.md).
  - The fault rules are HEURISTICS, not validated biomechanics. Have a coach
    review them before trusting the output.

Usage:
    python swing_coach.py path/to/swing.mp4 --hand right --view down-the-line
    python swing_coach.py path/to/swing.mp4 --annotate out.mp4

Shoot tips: fixed camera on a tripod, good light, a full swing in frame, one of
two standard views:
  - down-the-line: camera behind the golfer, looking down the target line.
  - face-on:       camera facing the golfer.
Different views reveal different faults; tell the tool which one you shot.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field

import cv2
import numpy as np

import posture as posture_mod

try:
    import mediapipe as mp
except ImportError:
    sys.exit(
        "mediapipe is not installed. Run:  pip install -r requirements.txt"
    )

# MediaPipe Pose landmark indices we care about.
NOSE = 0
L_SHOULDER, R_SHOULDER = 11, 12
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24


@dataclass
class FrameSample:
    """Normalized (0..1) pose landmarks for one frame, plus visibility."""
    idx: int
    landmarks: np.ndarray  # shape (33, 4): x, y, z, visibility
    ok: bool


@dataclass
class SwingEvents:
    address: int
    top: int
    impact: int


@dataclass
class Feedback:
    priority: int          # lower = more important
    title: str
    detail: str


@dataclass
class Analysis:
    fps: float
    events: SwingEvents
    tempo_ratio: float | None
    head_sway_pct: float | None
    posture: list = field(default_factory=list)  # list[posture_mod.PostureCheck]
    feedback: list[Feedback] = field(default_factory=list)


def lead_wrist_index(hand: str) -> int:
    """The lead hand is the top hand on the grip: left wrist for a RH golfer."""
    return L_WRIST if hand == "right" else R_WRIST


def read_pose(video_path: str, min_conf: float = 0.5) -> tuple[list[FrameSample], float, tuple[int, int]]:
    """Run MediaPipe Pose over every frame; return samples, fps, (w, h)."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        sys.exit(f"Could not open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    samples: list[FrameSample] = []
    with mp.solutions.pose.Pose(
        model_complexity=1,
        min_detection_confidence=min_conf,
        min_tracking_confidence=min_conf,
    ) as pose:
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            res = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if res.pose_landmarks:
                lms = np.array(
                    [[p.x, p.y, p.z, p.visibility] for p in res.pose_landmarks.landmark],
                    dtype=np.float32,
                )
                samples.append(FrameSample(idx, lms, ok=True))
            else:
                samples.append(FrameSample(idx, np.zeros((33, 4), np.float32), ok=False))
            idx += 1
    cap.release()
    return samples, fps, (w, h)


def detect_events(samples: list[FrameSample], lead_wrist: int) -> SwingEvents:
    """
    Heuristic event detection from the lead-hand vertical path.

    Image y grows downward, so the TOP of the backswing is the frame where the
    lead wrist reaches its MINIMUM y (highest point). Address is the settled
    start before the hands rise; impact is when the hands return to roughly
    address height on the way down.
    """
    valid = [s for s in samples if s.ok]
    if len(valid) < 10:
        sys.exit("Not enough frames with a detected body. Check framing/lighting.")

    wrist_y = np.array([s.landmarks[lead_wrist, 1] for s in valid])
    idxs = np.array([s.idx for s in valid])

    top_pos = int(np.argmin(wrist_y))           # highest hands
    top_idx = int(idxs[top_pos])

    # Address: last relatively-still frame before the hands start rising.
    start_pos = 0
    for i in range(1, top_pos):
        if wrist_y[i] < wrist_y[0] - 0.03:       # hands have clearly risen
            start_pos = max(0, i - 1)
            break
    address_idx = int(idxs[start_pos])
    address_y = float(wrist_y[start_pos])

    # Impact: first frame after top where hands return to ~address height.
    impact_pos = len(valid) - 1
    for i in range(top_pos, len(valid)):
        if wrist_y[i] >= address_y - 0.02:
            impact_pos = i
            break
    impact_idx = int(idxs[impact_pos])

    return SwingEvents(address=address_idx, top=top_idx, impact=impact_idx)


def _sample_at(samples: list[FrameSample], idx: int) -> FrameSample:
    return min(samples, key=lambda s: abs(s.idx - idx))


def compute_tempo(events: SwingEvents) -> float | None:
    back = events.top - events.address
    down = events.impact - events.top
    if back <= 0 or down <= 0:
        return None
    return round(back / down, 2)


def compute_head_sway(samples: list[FrameSample], events: SwingEvents) -> float | None:
    """Lateral head travel (address→impact) as % of shoulder width. Lower is steadier."""
    a = _sample_at(samples, events.address)
    seg = [s for s in samples if events.address <= s.idx <= events.impact and s.ok]
    if not seg or not a.ok:
        return None
    nose_x = [s.landmarks[NOSE, 0] for s in seg]
    sway = max(nose_x) - min(nose_x)
    shoulder_w = abs(a.landmarks[L_SHOULDER, 0] - a.landmarks[R_SHOULDER, 0]) or 0.15
    return round(100.0 * sway / shoulder_w, 1)


def build_feedback(analysis: Analysis, view: str) -> list[Feedback]:
    fb: list[Feedback] = []

    # Posture (setup) faults first — they're root causes and easiest to fix.
    for pc in analysis.posture:
        if not pc.confident:
            fb.append(Feedback(4, f"Posture: can't assess {pc.name.lower()}",
                               "Relevant joints weren't clearly visible — re-shoot on a "
                               "tripod, well lit, whole body in frame."))
        elif pc.band == posture_mod.RED:
            fb.append(Feedback(1, f"Posture: {pc.name.lower()} off",
                               f"{pc.cue} (measured {pc.value}{pc.unit})"))
        elif pc.band == posture_mod.AMBER:
            fb.append(Feedback(3, f"Posture: {pc.name.lower()} borderline",
                               f"{pc.cue} (measured {pc.value}{pc.unit})"))

    t = analysis.tempo_ratio
    if t is not None:
        if t < 2.2:
            fb.append(Feedback(1, "Quick backswing / rushed transition",
                               f"Tempo ~{t}:1 (pros ≈ 3:1). Your downswing is nearly as long "
                               "as your backswing — you're rushing the transition. Drill: "
                               "count '1-2-3' back, '1' down."))
        elif t > 3.8:
            fb.append(Feedback(2, "Slow/loose transition",
                               f"Tempo ~{t}:1 (pros ≈ 3:1). Backswing is very long relative to "
                               "the downswing — watch for a pause/collapse at the top."))
        else:
            fb.append(Feedback(5, "Tempo looks solid",
                               f"Tempo ~{t}:1, close to the tour-average ~3:1. Keep it."))

    s = analysis.head_sway_pct
    if s is not None:
        if s > 35:
            fb.append(Feedback(1, "Head/upper-body sway",
                               f"Head moves ~{s}% of shoulder width laterally before impact. "
                               "That's a lot of sway — stabilize your center. Drill: swing with "
                               "your trail foot back / against a wall."))
        elif s > 20:
            fb.append(Feedback(3, "Some lateral head movement",
                               f"Head moves ~{s}% of shoulder width. A little slide is fine; "
                               "keep an eye on it."))
        else:
            fb.append(Feedback(6, "Stable head/center",
                               f"Head stays steady (~{s}% of shoulder width). Good."))

    if not fb:
        fb.append(Feedback(9, "Could not derive coaching",
                           "Pose or event detection was too unreliable on this clip. "
                           "Re-shoot on a tripod, well lit, whole swing in frame."))

    fb.sort(key=lambda f: f.priority)
    return fb


_BAND_BGR = {
    posture_mod.GREEN: (0, 200, 0),
    posture_mod.AMBER: (0, 200, 255),
    posture_mod.RED: (0, 0, 255),
}


def _worst_band(checks: list) -> str:
    for band in (posture_mod.RED, posture_mod.AMBER, posture_mod.GREEN):
        if any(c.confident and c.band == band for c in checks):
            return band
    return posture_mod.GREEN


def draw_annotations(video_path: str, out_path: str, samples: list[FrameSample],
                     events: SwingEvents, posture_checks: list) -> None:
    """Write a replay video with the skeleton drawn, events labeled, and the
    address-frame spine line recolored green/amber/red by posture band."""
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    conns = mp.solutions.pose.POSE_CONNECTIONS
    by_idx = {s.idx: s for s in samples}
    labels = {events.address: "ADDRESS", events.top: "TOP", events.impact: "IMPACT"}
    spine_color = _BAND_BGR[_worst_band(posture_checks)]

    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        s = by_idx.get(idx)
        if s is not None and s.ok:
            pts = [(int(p[0] * w), int(p[1] * h)) for p in s.landmarks]
            for a, b in conns:
                cv2.line(frame, pts[a], pts[b], (0, 255, 0), 2)
            for x, y in pts:
                cv2.circle(frame, (x, y), 3, (0, 200, 255), -1)
            # Spine line, recolored by posture band on the address frame.
            top_pt, bot_pt = posture_mod.ghost_spine_line(s.landmarks, w, h)
            color = spine_color if idx == events.address else (200, 200, 200)
            cv2.line(frame, top_pt, bot_pt, color, 4)
        if idx in labels:
            cv2.putText(frame, labels[idx], (20, 50), cv2.FONT_HERSHEY_SIMPLEX,
                        1.2, (0, 0, 255), 3)
        writer.write(frame)
        idx += 1
    cap.release()
    writer.release()


def analyze(video_path: str, hand: str, view: str, annotate: str | None) -> Analysis:
    samples, fps, _ = read_pose(video_path)
    events = detect_events(samples, lead_wrist_index(hand))
    address = _sample_at(samples, events.address)
    posture_checks = (
        posture_mod.check_address_posture(address.landmarks, hand, view)
        if address.ok else []
    )
    analysis = Analysis(
        fps=fps,
        events=events,
        tempo_ratio=compute_tempo(events),
        head_sway_pct=compute_head_sway(samples, events),
        posture=posture_checks,
    )
    analysis.feedback = build_feedback(analysis, view)
    if annotate:
        draw_annotations(video_path, annotate, samples, events, posture_checks)
    return analysis


def main() -> None:
    ap = argparse.ArgumentParser(description="CV golf-swing coaching prototype (pose only).")
    ap.add_argument("video", help="Path to a swing video (mp4/mov).")
    ap.add_argument("--hand", choices=["right", "left"], default="right",
                    help="Golfer's dominant/lead side (right-handed default).")
    ap.add_argument("--view", choices=["down-the-line", "face-on"], default="down-the-line")
    ap.add_argument("--annotate", metavar="OUT.mp4", default=None,
                    help="Also write an annotated replay video to this path.")
    args = ap.parse_args()

    a = analyze(args.video, args.hand, args.view, args.annotate)

    print("\n=== Swing analysis (pose-only, heuristic) ===")
    print(f"  fps: {a.fps:.0f}   events(frame): address={a.events.address} "
          f"top={a.events.top} impact={a.events.impact}")
    print(f"  tempo (back:down): {a.tempo_ratio}   head sway: {a.head_sway_pct}% of shoulder width")
    if a.posture:
        print("\n--- Address posture ---")
        for pc in a.posture:
            mark = pc.band.upper() if pc.confident else "UNKNOWN"
            print(f"  [{mark:>7}] {pc.name}: {pc.value}{pc.unit}")
    print("\n--- Coaching (most important first) ---")
    for i, f in enumerate(a.feedback, 1):
        print(f"  {i}. {f.title}\n     {f.detail}")
    if args.annotate:
        print(f"\nAnnotated replay written to: {args.annotate}")
    print("\nNote: heuristic prototype. Validate rules with a coach; single-view "
          "pose sees only some faults.\n")


if __name__ == "__main__":
    main()
