# Decision: should the CV be "trained on different professionals" so users can pick a pro?

**Short answer: yes — as a *coaching / comparison* feature, framed carefully. It's
a strong, marketable differentiator and technically reasonable. But it is a
*good* idea only if you understand what "trained on a pro" can and cannot mean.
Framed the wrong way it's an expensive dead end.**

---

## 1. First, disambiguate what "trained on a pro" means

There are three very different things people mean by this. Only two are good ideas.

### Interpretation A — "The detector/tracker only works if trained per pro" ❌
The core CV that *detects* the ball, club, and body should be **pro-agnostic**.
A ball is a ball; a club is a club; a skeleton is a skeleton. You do **not** want
detection accuracy to depend on which pro was selected — that would mean
maintaining N separate perception models, N times the data cost, and worse
accuracy for everyone. **Reject this interpretation.** Detection is one shared,
diverse-data model.

### Interpretation B — "Compare the user's measured swing to a pro's reference model" ✅ (the good one)
You capture pro swings (or license motion-capture / broadcast data), build a
**reference profile** per pro — their tempo ratio, swing plane, sequencing
(hip→torso→arm→club kinematic sequence), attack angle, club path signature — and
then **score/coach the user against that chosen reference.** The perception is
shared; the *target template* is what changes when the user picks a pro. This is
the version that's genuinely valuable and very doable.

### Interpretation C — "Generate/translate the user's swing into a pro's style" ⚠️ (advanced, later)
Style-transfer / generative overlay ("here's your swing morphed toward Rory's").
Cool demo, real research effort, and easy to make gimmicky or misleading. Park it
as a v2+ "wow" feature, not a foundation.

**So: build B. Keep detection pro-agnostic. Treat C as future flair.**

---

## 2. Why interpretation B is a good idea

- **Differentiation & marketing.** "Pick a tour pro and train toward their swing"
  is an instantly understandable hook that competitors' raw-numbers apps lack.
- **Motivation & retention.** Aspirational targets ("get your tempo to 3:1 like
  the pros", "match this pro's kinematic sequence") drive engagement and give you
  natural progress metrics and content.
- **Technically tractable.** A "pro profile" is a compact set of reference
  features + tolerance bands. Comparing user features to a template is cheap and
  explainable — no giant model, no per-pro perception training.
- **Content & partnerships flywheel.** Each pro profile is licensable content;
  you can add pros over time, run "pro of the month," and pursue endorsements.
- **Coaching honesty is possible.** You can show *which* dimensions the user
  matches and which they don't, rather than a black-box score.

## 3. The real risks / why it can go wrong

| Risk | Explanation | Mitigation |
| --- | --- | --- |
| **"Copy a pro" is bad coaching** | Pros' swings suit *their* bodies, mobility, and speed. Blindly matching a pro can cause injury or worse golf for an amateur. | Frame pros as **reference points on specific dimensions** (tempo, sequence, face control), not as a whole-body "become this person" target. Add a coach-reviewed safety layer. |
| **Body-type mismatch** | User can't physically achieve a pro's positions. | Normalize/scale reference by body proportions; compare *ratios and sequencing* (scale-invariant) rather than absolute positions. |
| **Licensing / likeness rights** | Using a named pro's name, likeness, or swing data commercially needs rights. | License real pros, OR ship **anonymized archetypes** ("Tour Tempo", "Power Fade", "Smooth Swinger") first; add named pros via deals later. This also de-risks legal from day one. |
| **Data acquisition per pro** | You need clean, high-quality reference data for each pro. | Mocap or multi-camera capture sessions with licensed pros; or derive profiles from validated biomechanics literature for archetypes. |
| **Perceived accuracy** | If comparison feels arbitrary, trust collapses. | Show the specific measured dimensions and tolerances; make it explainable, not a mystery grade. |
| **Scope creep into interpretation A/C** | Team drifts into per-pro perception models or generative style transfer. | Hard architectural line: **one shared perception model; pro = swappable reference template.** |

## 4. Recommended design

1. **Perception layer: pro-agnostic.** One shared, diverse-data model set (pose,
   club, ball). Never branch detection on pro selection.
2. **Reference-profile layer: per pro/archetype.** A profile = a vector of
   scale-invariant swing features (tempo ratio, kinematic sequence timing, swing
   plane angle, attack angle, path/face signatures) + acceptable tolerance bands.
3. **Comparison/coaching layer.** Score the user's measured features against the
   selected profile, dimension by dimension, and generate targeted, safe cues.
4. **Ship archetypes first, named pros later.** "Tour Tempo / Power / Smooth"
   archetypes derived from biomechanics literature sidestep licensing and let you
   validate the whole feature before spending on pro capture + rights deals.
5. **Keep interpretation C (style transfer) out of the MVP.**

## 5. Verdict

> **Do it — as a swappable "reference profile" you compare the user against, not
> as per-pro computer vision.** Start with anonymized swing *archetypes* to prove
> the feature and dodge licensing, then add named, licensed pros as premium
> content. Compare *scale-invariant* dimensions (tempo, sequencing, plane) rather
> than telling amateurs to physically become a specific pro, and keep one shared,
> pro-agnostic perception model underneath. In that form it's one of the strongest
> differentiators available to this product. In the "the CV must be trained per
> pro" form, it's a costly mistake — don't build that.**
