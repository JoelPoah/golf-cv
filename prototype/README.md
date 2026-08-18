# Prototype: pose-only swing coach

The fastest way to validate the coaching CV + feedback logic on real swing
videos, before porting to mobile. **This is a lab tool, not the product.**

## Run it
```bash
cd prototype
python -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt
python swing_coach.py path/to/swing.mp4 --hand right --view down-the-line
# add --annotate out.mp4 to get a replay video with the skeleton + events drawn
```

## Shooting the video
- **Tripod**, fixed camera, good light.
- Whole swing in frame, one club.
- Pick a view and pass it in:
  - `down-the-line` — camera behind you, down the target line.
  - `face-on` — camera facing you.
  - Different views expose different faults; ideally capture both.

## What you get
- Detected swing events (address / top / impact) from the lead-hand path.
- **Tempo** (backswing:downswing ratio; tour ≈ 3:1).
- **Head sway** as a % of shoulder width.
- **Address posture check** (`posture.py`): spine tilt / hip hinge, knee flex,
  stance width — each classified green/amber/red vs a body-scaled band, and
  **confidence-gated** (occluded/low-visibility joints report "unknown" instead of
  a false flag). The annotated replay recolors the spine line by band at address.
- Prioritized, plain-language coaching (posture root-causes first, then swing).
- Optional annotated replay video.

See [`../docs/posture-feedback.md`](../docs/posture-feedback.md) for the full
design of *how* to detect and communicate bad posture (the detection is the easy
half; communicating it without eroding trust is the hard half).

## Honesty about limits
- Pose-only and **heuristic** — not validated biomechanics. Have a coach review
  the fault rules before trusting them.
- Event detection is a simple lead-hand-height heuristic; a messy or partial clip
  will fool it. Re-shoot rather than trust a bad read.
- A single camera is ~2D; depth is inferred. Some faults only show from one view.

## Next steps toward the real thing
1. Expand/validate the fault library with a coach (plane, kinematic sequence,
   early extension, casting, reverse spine).
2. Replace the height heuristic with a more robust event detector.
3. Port the validated logic on-device (Core ML/Vision on iOS, MediaPipe/TFLite on
   Android) for the sub-second live-feedback loop.
4. Add the pro/archetype reference-profile comparison (see
   `../docs/pro-training-decision.md`).
