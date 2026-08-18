# Phased roadmap

The ordering is deliberate: prove the achievable, valuable parts first; defer the
research-grade parts; never let launch-monitor accuracy block the coaching product.

## Phase 0 — De-risk the capture path (weeks)
- Prototype **high-FPS capture + manual shutter** on both iOS and Android.
- Confirm you can reliably get 240 FPS clips with low motion blur in real light.
- Add **audio impact detection**. This phase decides whether the whole thing is
  feasible on the target phones — do it before building anything on top.

## Phase 1 — Coaching-only MVP (months)
- On-device **pose** → tempo, swing plane, kinematic sequence, basic fault
  detection (over-the-top, early extension, casting, sway).
- **Post-shot text feedback within ~1 s** (capture → analyze buffer → result).
- Single phone + tripod. No ball simulation yet. **This is a shippable product.**

## Phase 2 — Reference profiles ("train toward a pro")
- Build the **archetype** reference profiles first (Tour Tempo / Power / Smooth)
  from biomechanics literature — no licensing needed.
- Add the comparison/coaching layer that scores the user vs the selected profile
  on scale-invariant dimensions.
- Later: license **named pros**, capture their reference data, sell as premium
  content. (See `pro-training-decision.md`.)

## Phase 3 — Ball flight / simulator (estimated)
- Add **club + ball detectors/trackers** (requires labeled data collection).
- **Calibration mat / reference markers**; ideally **stereo (second phone)**.
- Estimate ball speed / launch / direction; **model spin** from club+physics.
- Physics ball-flight model → playable range/course. Label numbers "estimated"
  and validate against a real launch monitor.

## Phase 4 — Polish & differentiate
- Session history, progress tracking, drills tied to detected faults.
- Optional cloud deep-review.
- (v2+) Interpretation C: generative "morph toward pro" visualization, if it
  proves genuinely useful rather than gimmicky.

## Continuous throughout
- **Dataset diversity** (handedness, body types, skin tones, lighting, backgrounds)
  for both accuracy and fairness.
- **Validate against ground truth** (a real launch monitor) and publish error bars.
- **Coach-in-the-loop** review of all coaching logic for safety and correctness.
