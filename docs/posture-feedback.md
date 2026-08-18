# Highlighting to a user when their posture is off

This is really two problems, and it's worth keeping them separate:

1. **Detection** — deciding, from pose, that posture *is* off (and by how much).
2. **Communication** — telling the user in a way that actually changes behavior.

Most tools get (1) roughly right and (2) badly wrong. Good communication is what
makes a coaching tool feel like a coach instead of a spreadsheet.

---

## Part 1 — What "posture off" means, measurably

Posture in the golf swing is mostly a **setup (address)** concern plus a few
**dynamic** faults that show up mid-swing. Both are measurable from pose. Define
each fault as a **geometric measurement + a tolerance band**, and always check
against a *reference the user can actually hit* (their own good reps, or a
body-scaled ideal — not a pro's absolute joint positions).

### Setup / address faults (check at the address frame)
| Fault | Measurement (from pose landmarks) | Best camera view |
| --- | --- | --- |
| **Spine tilt / hunched or too upright** | Angle of the shoulder-midpoint→hip-midpoint line vs vertical | down-the-line |
| **Insufficient hip hinge** | Hip angle (shoulder–hip–knee); too straight = standing up | down-the-line |
| **Knee flex** | Knee angle (hip–knee–ankle) | face-on / down-the-line |
| **Stance width** | Ankle separation vs shoulder width | face-on |
| **Weight/lean bias** | Horizontal offset of head/pelvis vs mid-stance | face-on |
| **Arm hang** | Wrist X vs shoulder X (arms reaching vs hanging) | down-the-line |

### Dynamic posture faults (check across the swing)
| Fault | Measurement | View |
| --- | --- | --- |
| **Early extension** | Hips move *toward* the ball / pelvis rises during downswing (hip line drifts closer to camera / upward) | down-the-line |
| **Loss of posture / standing up** | Spine angle straightens vs its address value | down-the-line |
| **Reverse spine** | Upper spine leans toward target at the top | face-on |
| **Sway / slide** | Lateral head/pelvis travel beyond a band | face-on |
| **Head drop/lift** | Vertical head travel beyond a band | either |

### Turning a measurement into "off"
- **Reference-relative, not absolute.** Compare to the user's own baseline (a
  saved "good" setup) or a body-scaled ideal. Absolute degrees mislead across body
  types.
- **Tolerance bands with hysteresis.** e.g. spine tilt within ±X° = green, ±X–Y°
  = amber, beyond = red. Add hysteresis so a value hovering at the boundary
  doesn't flicker red/green.
- **Confidence-gated.** Every landmark has a visibility score; if the relevant
  joints are low-confidence (occluded, bad light, wrong view), **say "can't see
  clearly," don't guess.** A wrong red flag destroys trust faster than a missed one.
- **View-aware.** Only evaluate faults the current view can actually see (don't
  claim spine tilt from a face-on clip).

---

## Part 2 — How to *highlight* it (the part that matters)

### Principles
1. **One thing at a time, prioritized.** Surface the single most impactful fault,
   not a wall of red. Root-cause first (setup faults often cause the dynamic ones).
2. **Show, don't just tell.** Numbers alone don't teach posture — the body needs
   to *see* the difference. Pair every callout with a visual.
3. **Positive framing + a direction to move.** "Tilt from your hips a touch more"
   beats "BAD POSTURE." Tell them which way to move and by roughly how much.
4. **Reference overlay, not a verdict.** The strongest signal is *their line vs the
   target line*, side by side, so they self-correct.
5. **Escalate only when persistent.** Flag a fault after it repeats, not on a
   single noisy frame.
6. **Never punish low confidence.** Degraded pose → guidance to fix the *capture*,
   not a fake fault.

### Visual vocabulary (pick a few, stay consistent)
| Technique | What it's good for | Notes |
| --- | --- | --- |
| **Skeleton recolor** | Instant "this joint/segment is the problem" | Green = in-band, amber = borderline, red = off. Recolor only the offending segment, not the whole body. |
| **Reference/ghost overlay** | Posture & angles | Draw the target spine/hip line (from baseline or ideal) as a faint "ghost" the user tries to match. Most intuitive single technique. |
| **Angle arc + number** | Precise setup angles | Draw the measured angle as an arc at the joint with the value; color by band. |
| **Guide lines** | Spine tilt, sway, early extension | A vertical reference line + the user's spine line; the gap is the error. A fixed "posture box" the pelvis should stay inside shows sway/early extension vividly. |
| **Directional nudge arrow** | "Which way to move" | Short arrow on the segment showing the correction direction. |
| **Trace/heat trail** | Dynamic faults | Trail the pelvis/head path across the swing; drift out of the box = the fault. |

### Feedback timing / modality
- **At address, before the swing:** a live "setup check" is the highest-value,
  lowest-difficulty win — posture is mostly settable *before* motion. A simple
  live green/amber/red on the spine line while the user sets up lets them fix it
  in real time (this is genuinely real-time-feasible, unlike mid-swing ball
  tracking).
- **After the swing:** replay with the ghost overlay + one prioritized cue +
  optional voice ("stand up a little taller at address").
- **Modality:** color + a short text cue is the baseline; **audio/voice** is
  powerful for setup because the user is looking down at the ball, not the screen;
  **haptics** (phone buzz when they hit the correct position) works well for a
  live setup check.

### Anti-patterns to avoid
- A dashboard of 10 angles with no priority.
- Red flags on a single frame or on low-confidence pose.
- Absolute "correct" numbers applied to every body type.
- Criticism with no correction direction.
- Claiming faults the camera view can't actually see.

---

## Suggested minimum implementation (fits the existing prototype)
1. **Address setup check (do this first):** at the detected address frame, compute
   spine tilt, hip hinge, knee flex, stance width; classify each green/amber/red vs
   a body-scaled band; draw the **ghost spine line** + recolor the offending
   segment; emit one prioritized cue with a direction.
2. **One dynamic check:** early extension / loss of posture — compare downswing
   spine angle & pelvis depth to address; draw the address "posture box" and flag
   if the pelvis leaves it.
3. **Confidence gate + view gate** around both, with "re-shoot / can't see"
   messaging instead of false flags.

The prototype ships a first cut of the **address setup check** (spine tilt, hip
hinge, knee flex, stance width) with green/amber/red banding and a ghost-line
annotation, as a concrete starting point.
