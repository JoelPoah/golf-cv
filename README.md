# golf-sim-cv

A **camera-only** computer-vision tool that **coaches a golf swing**. Point a
camera at a golfer, and it teaches — tempo, sequencing, plane, and common faults —
with plain-language feedback. No radar, no launch monitor, no wearables, no ball
simulation.

> **Current scope: the coaching tool only.** The full "simulator + launch data"
> vision is documented but deferred — accurate ball flight from cameras alone is
> a research-grade problem, whereas pose-based coaching works well today. Start
> here; it's independently valuable and de-risks everything else.
>
> There's a **runnable starter prototype** in [`prototype/`](prototype/).

## What it does (current scope)

1. **Capture** the swing with an ordinary camera.
2. **Analyze** body pose → tempo, kinematic sequence, plane, stability, faults.
3. **Feedback** — immediate, prioritized, plain-language coaching ("over-the-top
   downswing", "rushed transition", "head sway"), one or two cues at a time.

Deferred (documented, not built): club/ball tracking, launch data, spin, and the
ball-flight simulator. See [`docs/research.md`](docs/research.md).

## Documentation

| Doc | What's in it |
| --- | --- |
| [`docs/mvp-coaching-tool.md`](docs/mvp-coaching-tool.md) | **Start here.** The narrowed scope: a pose-only CV coaching tool — what it measures, the feedback model, and the build path. |
| [`prototype/`](prototype/) | Runnable Python + MediaPipe starter that analyzes a swing video and prints coaching. |
| [`docs/research.md`](docs/research.md) | Full research: what it takes to build the *full* vision, camera-only feasibility, the CV pipeline, live-feedback latency budget, cost/effort, and risks. |
| [`docs/pro-training-decision.md`](docs/pro-training-decision.md) | Decision analysis: should the CV/coaching be "trained on different pros" so users can pick a pro to model? What that actually means, whether it's a good idea, and a recommended path. |
| [`docs/architecture.md`](docs/architecture.md) | Proposed system architecture and component breakdown. |
| [`docs/roadmap.md`](docs/roadmap.md) | Phased build plan from prototype to product. |

## The short version

- **Pose-based coaching from a camera is very achievable today** — that's why
  it's the current scope. The runnable prototype does it on a swing video.
- **Accurate ball/club launch data from cameras alone is the hard part** (high
  frame rate, calibration, stereo). It's documented and deferred, not in scope.
- **"Live" is a latency budget, not a feature.** Feedback within ~1 s of the shot
  (capture → analyze the buffered clip → result) is the realistic, feels-instant
  loop. True real-time overlay *during* the swing is much harder on a phone.
- **"Trained on different pros" is a coaching/comparison feature, not a detection
  feature** — framed that way it's a *good* idea and a strong differentiator;
  framed as "the CV only works if trained per pro," it's a trap. See the decision doc.
