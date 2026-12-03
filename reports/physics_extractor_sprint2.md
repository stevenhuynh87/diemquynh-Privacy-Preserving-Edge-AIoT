# Sprint 2 — PhysicsExtractor Implementation Status
Date: 2026-11-26

## Implemented
- PhysicsExtractor(joints, fps) -> dict
- Mass-weighted COM using approximate NTU-Winter14 mapping
- COM height h(t)
- Vertical velocity v_z(t) using Savitzky-Golay
- Peak absolute vertical acceleration a_peak
- Torso angle theta
- Ground duration T_ground when h_thr is supplied

## Verification
- Original Part 1 file: 10 tests passed when advisor reran it.
- New focused verification: see `reports/physics_extractor_verification.md`.
- Synthetic free-fall: PASS
- Coordinate translation invariance: PASS
- Two-argument interface: PASS

## Synthetic h_thr pilot
- Lying left COM: 0.3401 m
- Lying right COM: 0.3401 m
- Lying back COM: 0.2434 m
- Historical demo threshold: 0.3901 m (not the later 0.35 m trial,
  and not the HDM05 0.275 m trial).

These values are from manually constructed poses.
The threshold is NOT validated on real lying clips.
The v2 NPZ is local and absent from main, so these historical values
cannot be independently reproduced from this repository alone.

## Current limitations
- h_thr real-data calibration is pending.
- If h_thr is absent, T_ground returns None.
- Current implementation accepts NTU-style 25-joint poses.
- Input requires metres and z-up coordinates.
- Floor calibration is not implemented. Optional tracking state now
  produces per-frame diagnostic flags; no inferred joints are corrected.
- Winter14-to-NTU anatomical mapping is approximate.
- Savitzky-Golay defaults are implementation choices.

## Status
Core implementation and synthetic tests: COMPLETED.
Real-pose validation and h_thr calibration: PENDING.
Ready for advisor review with limitations disclosed.
