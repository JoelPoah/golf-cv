# Proposed architecture

Camera-only, mobile-first. On-device for the live loop; cloud only for
non-realtime work (heavy review, pro-profile updates, account/data sync).

```
┌──────────────────────────── Phone (native) ────────────────────────────┐
│                                                                         │
│  Camera capture (high-FPS, manual shutter/ISO)                          │
│        │                                                                │
│        ▼                                                                │
│  Ring frame buffer  ──────────────► Audio impact trigger (mic)          │
│        │                                    │                           │
│        ▼                                    ▼                           │
│  Swing segmenter (address→top→impact→finish)                            │
│        │                                                                │
│        ├──► Pose model (on-device, real-time)                           │
│        ├──► Club detector + tracker (on buffered clip)                  │
│        └──► Ball detector + trajectory fit (on buffered clip)           │
│        │                                                                │
│        ▼                                                                │
│  Feature extractor  → { tempo, plane, sequence, path/face proxy,        │
│                         ball speed/launch/direction (estimated) }       │
│        │                                                                │
│        ├──► Physics/ball-flight model ──► Simulated shot (sim/render)   │
│        │                                                                │
│        └──► Coaching engine (rules first, ML later)                     │
│                   │            ▲                                        │
│                   │            │ selected reference profile             │
│                   ▼            │                                        │
│           Live feedback UI  ◄──┘                                        │
│                                                                         │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ (non-realtime only)
                                  ▼
┌──────────────────────────── Cloud ─────────────────────────────────────┐
│  • Pro / archetype reference-profile store (swappable templates)        │
│  • Model registry + OTA model updates                                   │
│  • Optional deep post-shot review / session history                     │
│  • Account, progress, content                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

## Key architectural rules
1. **The live loop never depends on the network.** Capture → impact → feature →
   feedback all run on-device so it works in a garage/range and feels instant.
2. **One shared, pro-agnostic perception stack.** Selecting a pro swaps a
   *reference profile* (data), never a *detection model*.
3. **Capture-then-analyze-buffer, not per-frame-real-time.** High-FPS frames are
   buffered; heavy trackers run on the ~1 s buffered clip after impact.
4. **Everything ball-launch is labeled "estimated" and gated behind calibration**
   (tripod + mat, ideally a second phone for stereo).
5. **Native camera/CV hot path; cross-platform UI is fine.** Don't fight the
   platform on the high-FPS capture path.

## Suggested initial repo layout (when scaffolding code)
```
/apps/mobile        # native camera + CV live loop (iOS/Android)
/packages/cv        # detectors, trackers, pose glue, calibration
/packages/physics   # ball-flight model
/packages/coaching  # fault rules + reference-profile comparison
/packages/profiles  # pro/archetype reference profiles (data)
/services/api        # cloud: profiles, model registry, accounts (non-realtime)
/docs                # this research
```
