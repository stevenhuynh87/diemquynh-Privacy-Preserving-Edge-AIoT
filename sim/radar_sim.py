"""E0 geometric radar proxy; no RF propagation or chirp model."""

import numpy as np


class RadarSimL2:
    """Sample cylindrical surfaces around skeleton bones.

    Output: (T, N, 4), camera XYZ metres and signed radial m/s.
    The cylinder radius is an explicit pilot assumption, not anatomy.
    """

    BONES = (
        (0, 1), (1, 20), (20, 2), (2, 3),
        (20, 4), (4, 5), (5, 6), (6, 7),
        (20, 8), (8, 9), (9, 10), (10, 11),
        (0, 12), (12, 13), (13, 14), (14, 15),
        (0, 16), (16, 17), (17, 18), (18, 19),
    )

    def __init__(
        self,
        *,
        sensor_origin=(0.0, 0.0, 0.0),
        points_per_bone=3,
        points_per_ring=4,
        surface_radius_m=0.05,
    ):
        self.sensor_origin = np.asarray(sensor_origin, dtype=float)
        if (
            self.sensor_origin.shape != (3,)
            or not np.isfinite(self.sensor_origin).all()
        ):
            raise ValueError("sensor_origin must be finite XYZ")
        if (
            isinstance(points_per_bone, bool)
            or not isinstance(points_per_bone, int)
            or points_per_bone < 2
        ):
            raise ValueError("points_per_bone must be integer >= 2")
        if (
            isinstance(points_per_ring, bool)
            or not isinstance(points_per_ring, int)
            or points_per_ring < 3
        ):
            raise ValueError("points_per_ring must be integer >= 3")
        if not np.isfinite(surface_radius_m) or surface_radius_m <= 0:
            raise ValueError("surface_radius_m must be finite and positive")

        self.points_per_bone = points_per_bone
        self.points_per_ring = points_per_ring
        self.surface_radius_m = float(surface_radius_m)

    def simulate(self, joints, fps):
        pose = np.asarray(joints, dtype=float)
        if pose.ndim != 3 or pose.shape[1:] != (25, 3) or len(pose) < 2:
            raise ValueError("joints must be (T,25,3), T >= 2")
        if not np.isfinite(pose).all() or not np.isfinite(fps) or fps <= 0:
            raise ValueError("Finite joints and positive fps required")

        a, b = np.array(self.BONES).T
        axis = pose[:, b] - pose[:, a]
        length = np.linalg.norm(axis, axis=-1, keepdims=True)
        unit_axis = np.divide(
            axis, length, out=np.zeros_like(axis), where=length > 0
        )
        unit_axis = np.where(
            length > 0, unit_axis, [0.0, 0.0, 1.0]
        )

        reference = np.zeros_like(unit_axis)
        reference[..., 2] = 1.0
        reference = np.where(
            np.abs(unit_axis[..., 2:3]) > 0.9,
            [0.0, 1.0, 0.0],
            reference,
        )
        fallback = np.cross(unit_axis, reference)
        fallback /= np.linalg.norm(fallback, axis=-1, keepdims=True)

        # Keep ring orientation continuous between frames.
        normal1 = np.empty_like(fallback)
        normal1[0] = fallback[0]
        for t in range(1, len(pose)):
            projected = normal1[t - 1] - (
                np.sum(
                    normal1[t - 1] * unit_axis[t],
                    axis=-1,
                    keepdims=True,
                ) * unit_axis[t]
            )
            size = np.linalg.norm(projected, axis=-1, keepdims=True)
            normal1[t] = np.where(
                size > 1e-8,
                projected / np.maximum(size, 1e-8),
                fallback[t],
            )
        normal2 = np.cross(unit_axis, normal1)

        ratio = np.linspace(0, 1, self.points_per_bone)
        center = (
            (1 - ratio)[None, None, :, None] * pose[:, a, None, :]
            + ratio[None, None, :, None] * pose[:, b, None, :]
        )

        angles = (
            2 * np.pi * np.arange(self.points_per_ring)
            / self.points_per_ring
        )
        offset = self.surface_radius_m * (
            normal1[:, :, None, None, :]
            * np.cos(angles)[None, None, None, :, None]
            + normal2[:, :, None, None, :]
            * np.sin(angles)[None, None, None, :, None]
        )
        points = (
            center[:, :, :, None, :] + offset
        ).reshape(len(pose), -1, 3)

        velocity = np.gradient(points, 1 / fps, axis=0)
        direction = points - self.sensor_origin
        distance = np.linalg.norm(direction, axis=2)
        unit = np.divide(
            direction,
            distance[:, :, None],
            out=np.zeros_like(direction),
            where=distance[:, :, None] > 0,
        )
        radial = np.sum(velocity * unit, axis=2)

        return np.concatenate(
            (points, radial[:, :, None]), axis=2
        ).astype(np.float32)
