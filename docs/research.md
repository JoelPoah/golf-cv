# Research: building a camera-only mobile golf simulator with live CV swing feedback

This document answers the core question: **what does it actually take to build
this, and where are the hard parts?** It is written for the chosen constraints:
**camera-only sensing** (no radar / photometric launch monitor / wearables) and
**mobile as the delivery platform**.

---

## 1. The two products hiding inside "golf simulator + swing analyzer"

It's important to separate these because they have wildly different difficulty:

| Sub-product | What it measures | Camera-only difficulty (phone) |
| --- | --- | --- |
| **A. Swing / body coach** | Body pose, tempo, sequencing, plane, faults ("over the top", "early extension", "casting") | **Moderate — achievable today.** Pose estimation from a single phone camera is mature. |
| **B. Launch monitor / simulator** | Ball speed, launch angle, spin, club head speed, club path, face angle → ball flight | **Hard — the make-or-break part.** Extracting accurate launch data from cameras alone is a genuine engineering/CV research problem. |

Almost every "camera-only" product that works well leans heavily on **A** and
approximates **B**. Commercial camera launch monitors that get **B** right
(e.g. photometric systems) use **dedicated high-speed cameras (2,000–10,000+
FPS), controlled lighting, fixed geometry, and calibrated stereo rigs** — not a
handheld phone. Radar systems (Doppler) sidestep cameras entirely. Knowing this
up front stops you from promising phone-camera launch-monitor accuracy you
can't hit.

**Design implication:** ship the coaching product first and make it genuinely
valuable on its own; treat accurate launch data as a progressive enhancement.

---

## 2. Why camera-only ball & club tracking is the hard part

To turn a swing into a realistic ball flight you need, at minimum:
- **Ball speed** (needs the ball's position across ≥2 frames with a *known time
  delta* and *known scale* → requires calibration).
- **Launch angle** (vertical) and **launch direction** (horizontal).
- **Spin** (backspin + side spin) — the single hardest quantity. Pros' irons
  spin 6,000–9,000 rpm. To measure spin optically you typically need to see
  markings/dimples on the ball across frames, which demands very high FPS and
  resolution, or a marked ball.
- **Club head speed, path, and face angle at impact** — the club is moving
  ~30 m/s (iron) and is motion-blurred at normal phone frame rates.

The physics problem:
- A golf ball leaving an iron travels ~40–70 m/s. At **240 FPS** it moves
  ~17–29 cm *per frame*. At **30/60 FPS** it's a blurred streak — unusable for
  speed/spin.
- Impact lasts **~0.0005 s (half a millisecond)**. You will essentially never
  catch the exact impact frame; you infer impact from before/after frames.

What this means concretely for a phone:
- **Frame rate is everything.** Modern phones can do **240 FPS (some 480–960
  FPS in short bursts)** at reduced resolution. You must use the slow-motion
  capture path, and you trade resolution for speed.
- **Motion blur** at these speeds still corrupts sub-pixel ball centroiding.
  Good lighting and short exposure (high shutter speed) matter as much as FPS.
- **Scale/΄depth from one camera is ambiguous.** A single camera can't recover
  true 3D speed/launch without either (a) a **stereo second camera**, (b) a
  **known reference object / calibrated mat with markers**, or (c) strong model
  priors. Two phones, or a phone plus a printed calibration mat, is the pragmatic
  route.

**Bottom line:** single handheld phone → good *relative* / *directional* ball
feedback and great body coaching. **Trustworthy absolute launch numbers →
needs stereo cameras, high FPS, fixed mounting, and calibration.** Budget for
that reality.

---

## 3. The computer-vision pipeline

A realistic on-device / near-device pipeline for the iron swing:

```
Camera (high-FPS)  →  Frame buffer (ring)  →  Swing segmentation
      │                                          (address → top → impact → follow-through)
      ▼
 ┌───────────────────────────────────────────────────────────────┐
 │ Parallel trackers                                             │
 │  • Body pose (skeleton keypoints)   ← MediaPipe/MoveNet/BlazePose│
 │  • Club detection & shaft/head track ← custom detector + tracker │
 │  • Ball detection & trajectory       ← small-object detector     │
 └───────────────────────────────────────────────────────────────┘
      ▼
 Impact detection (audio spike + ball-departure frame)
      ▼
 Feature extraction: tempo, plane, sequencing, club path/face proxy,
                     ball launch angle/direction, speed estimate
      ▼
 ┌──────────────────────────┐        ┌──────────────────────────┐
 │ Coaching engine          │        │ Ball-flight physics model │
 │ (fault detection + text) │        │ (launch → trajectory)     │
 └──────────────────────────┘        └──────────────────────────┘
      ▼                                        ▼
 Live feedback UI                       Simulated shot on course/range
```

### Building blocks and where they come from

| Component | Practical starting point | Notes |
| --- | --- | --- |
| **Body pose** | MediaPipe Pose / BlazePose, MoveNet, or Apple Vision body pose | Runs real-time on-device on modern phones. This is your fastest win. |
| **Club tracking** | Custom object detector (YOLO-class) fine-tuned on club heads/shafts + a Kalman/optical-flow tracker | No good off-the-shelf model; you'll label data. Motion blur is the enemy. |
| **Ball tracking** | Small-object detector + trajectory fit (RANSAC parabola) | Ball is tiny and fast; high FPS + ROI cropping around tee helps. |
| **Impact detection** | **Audio** (the "click" is a sharp transient) fused with the frame where the ball leaves | Audio is a cheap, reliable impact trigger — don't skip it. |
| **Launch estimation** | Fit ball positions in the first few post-impact frames; convert to speed/angle using calibration | Accuracy dominated by FPS + calibration, not the model. |
| **Spin** | Marked ball + high FPS logo/dimple tracking, or *estimate from club data + physics* | Direct optical spin on a phone is a research-grade problem; most phone products model it rather than measure it. |
| **Physics / ball flight** | Standard aerodynamic model (drag + Magnus lift), tuned to real launch-monitor data | Well-understood; not the bottleneck. |
| **Coaching engine** | Rule-based fault detection over pose/club features first; ML classifier later | Start rules-based — it's explainable and needs no big dataset. |

### On-device vs cloud
- **Capture + pose + impact detection → on-device** (latency, privacy, works
  offline at the range/garage).
- **Heavy model inference or "compare to pro" analysis → can be cloud**, but
  only for post-shot review, not the live loop.
- Mobile inference stack: **Core ML / Vision (iOS)**, **TensorFlow Lite / MediaPipe
  / NNAPI / GPU delegate (Android)**. Expect to maintain two native paths for
  the high-FPS camera + real-time inference; cross-platform (Flutter/RN) is fine
  for UI but you'll drop to native for the camera/CV hot path.

---

## 4. "Live" feedback: it's a latency budget

"Live" can mean two very different things — decide which you're promising:

1. **Immediate post-shot feedback (realistic):** golfer hits, and within
   **~0.5–1.5 s** they see numbers + a coaching cue + the simulated flight.
   Fully achievable on-device. This is what almost every product actually means
   by "live/instant."
2. **Real-time overlay *during* the swing (hard on a phone):** skeleton/plane
   drawn on the moving body in real time. Pose overlay at 30–60 FPS is doable;
   overlaying *club/ball* tracking in real time during a 240 FPS swing is not,
   because you can't run heavy detection on every high-FPS frame in real time on
   a phone. The usual trick: **capture at high FPS, analyze in the ~1 s after
   impact, then play it back with overlays.**

**Latency budget for the "instant" loop (target < ~1 s):**
| Stage | Rough budget |
| --- | --- |
| Buffer the swing window (high-FPS) | continuous |
| Detect impact (audio + frames) | < 50 ms after impact |
| Extract features / run trackers over the buffered clip | 300–700 ms |
| Physics + coaching text | < 50 ms |
| Render feedback + flight | < 150 ms |

The user *perceives* it as instant even though you're analyzing a buffered clip,
not literally the live frame. This "capture fast, analyze the buffer, show
result within a second" pattern is the single most important architectural
decision for the feel of the product.

---

## 5. What you need to build it — team, cost, time

**Skills required:**
- Mobile engineering with **native camera control** (high-FPS capture, manual
  shutter/ISO) — this is specialized and often underestimated.
- Computer vision / ML (detection, tracking, pose, dataset creation).
- A bit of **physics/aero modeling** for ball flight (or license/port a known model).
- 3D / game rendering for the sim view (Unity or a lightweight engine).
- Golf domain knowledge (a coach/pro to validate the coaching logic and to help
  label "good vs faulty" swings).

**Data:** the club/ball detectors need **labeled video** — hundreds to thousands
of swings across lighting, angles, handedness, club types, skin tones, and
backgrounds. Collecting and labeling this is a large, ongoing cost and a common
project-killer. Budget for it explicitly.

**Ballpark effort (order-of-magnitude, not a quote):**
- **Coaching-only MVP** (pose-based faults + tempo + plane, single phone, post-
  shot text feedback): a small team can get a credible prototype in **~2–4
  months**; a polished app in **~6–9 months**.
- **Adding believable ball flight / sim** (calibrated, stereo or mat-based launch
  estimate): **+3–6 months** and materially more data/testing.
- **Launch-monitor-grade accuracy from cameras alone:** research-grade;
  open-ended. Consider it a long-term bet or a hardware partnership.

**Hardware you'll want even for camera-only:**
- A **phone tripod/mount** (handheld ruins high-FPS analysis).
- A **calibration mat / reference markers** (turns pixels into meters).
- Good **lighting** (or design for it) — high shutter speed needs light.
- Optionally a **second phone** for stereo → the single biggest accuracy unlock.

---

## 6. Key risks & how to de-risk

| Risk | Why it bites | De-risk |
| --- | --- | --- |
| Phone-camera launch accuracy overclaimed | Users compare to real launch monitors and lose trust | Lead with coaching; label ball numbers as "estimated"; validate against a real launch monitor and publish the error bars |
| Spin measurement | Nearly impossible optically on a phone | Model spin from club/impact + physics; use a marked ball for "pro mode" |
| Motion blur / low light | Corrupts club & ball tracking | Enforce high shutter, guide users to light, detect and warn on bad capture |
| Data labeling cost | Detectors need lots of varied labeled swings | Start with pose (no labeling), bootstrap club/ball data, use active learning |
| Two-platform native camera work | High-FPS + manual camera differs iOS vs Android | Prototype the *capture* path first on both before building anything on top |
| "Live overlay during swing" expectation | Not feasible on phone at high FPS | Design the "capture → analyze buffer → sub-second result" UX from day one |
| Handedness, body types, skin tones, backgrounds | Pose/detectors degrade if data isn't diverse | Bake diversity into the dataset from the start (fairness *and* accuracy) |

---

## 7. Recommendation (feasibility verdict)

- **Yes, build it — but sequence it.** Camera-only body coaching on mobile is
  very doable and genuinely useful; that's your MVP and your moat is the
  coaching quality + UX.
- **Treat the "simulator/launch data" as a progressive enhancement**, gated
  behind a tripod + calibration mat (and ideally a second phone), with honest
  "estimated" labeling. Don't let it block the coaching product.
- **Design the whole thing around the "capture fast, analyze the buffered clip,
  deliver a result in under a second" loop** — that's what makes it feel live.

See [`pro-training-decision.md`](pro-training-decision.md) for the specific
question of training the CV on different professionals, and [`roadmap.md`](roadmap.md)
for the phased plan.
