# MVP: a CV coaching tool (no simulator, no launch data)

Scope narrowed to the achievable, valuable core: **a camera + computer-vision
tool that watches a golf swing and teaches the golfer** — tempo, sequencing,
plane, and common faults — with plain-language feedback. No ball flight, no launch
numbers, no spin. This is the part that works well on ordinary cameras today.

## Why this is the right thing to build first
- **It's feasible now.** Body-pose estimation from a single ordinary camera is
  mature and runs real-time. None of the hard launch-monitor physics is needed.
- **It's independently valuable.** Golfers pay for coaching feedback; they don't
  need a simulator for it to be useful.
- **It de-risks everything.** Everything you build here (pose pipeline, event
  detection, feedback UX, the "capture → analyze → feedback in <1 s" loop, the
  pro/archetype comparison) is reused if you later add ball flight.

## What it measures (all from pose, no ball needed)
| Signal | How | Coaching value |
| --- | --- | --- |
| **Tempo** | Frames from address→top vs top→impact → backswing:downswing ratio (pros ≈ 3:1) | Single most teachable, high-impact metric |
| **Swing plane** | Angle of the lead-arm/hand path relative to the body | "Over the top" / steep vs shallow |
| **Kinematic sequence** | Order/timing of hip → torso → arm rotation | The engine of a good swing |
| **Head/lower-body stability** | Head & hip lateral movement across the swing | Sway, slide, lift |
| **Common faults** | Rule checks over the above | Over-the-top, early extension, reverse spine, casting, sway |
| **Setup/posture** | Spine angle, stance, ball-position proxy at address | Fixes that fix everything downstream |

## Feedback model
- **Post-shot, within ~1 s:** capture the swing, analyze the buffered clip, then
  show a short prioritized list ("Fix first: over-the-top — your club drops
  outside the plane on the downswing") plus a replay with the skeleton/plane drawn.
- **One or two cues at a time**, ranked — not a dashboard of 15 numbers. Good
  coaching is prioritized, not exhaustive.
- **Drills** tied to the detected fault.
- Optional later: compare against a chosen **pro/archetype reference profile**
  (see `pro-training-decision.md`) — this slots straight into the same pipeline.

## Build path (fastest route to something real)
1. **Desktop/webcam Python + MediaPipe prototype** (this repo's `prototype/`) —
   fastest way to validate the CV + feedback logic on real swing videos. Not the
   product, just the lab.
2. **Port the validated logic to on-device mobile** (Core ML / Vision on iOS,
   MediaPipe / TFLite on Android) once the coaching logic is proven.
3. **Add the reference-profile comparison** (archetypes first, licensed pros later).

## Honesty guardrails (so it stays credible)
- **Single-camera pose is 2D-ish.** Depth is inferred; a face-on OR down-the-line
  view sees different faults. Tell the user which view to shoot, or use two angles.
- **It's heuristic coaching, not biomechanics ground truth.** Have a coach/pro
  validate the fault rules before trusting them.
- **Diverse data** (handedness, body types, skin tones, lighting, backgrounds) for
  accuracy and fairness — even pose models degrade outside their training
  distribution.
