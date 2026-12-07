import numpy as np
import pytest

from sim.radar_sim import RadarSimL2


def test_radial_translation_and_shape():
    pose = np.zeros((5, 25, 3))
    pose[:, :, 2] = 2 + np.arange(5)[:, None] / 10

    cloud = RadarSimL2().simulate(pose, fps=10)
    assert cloud.shape == (5, 240, 4)

    z = pose[:, 0, 2]
    expected = z / np.sqrt(z**2 + 0.05**2)
    np.testing.assert_allclose(
        cloud[:, :, 3],
        np.broadcast_to(expected[:, None], (5, 240)),
        atol=1e-5,
    )


def test_stationary_and_invalid_fps():
    pose = np.ones((5, 25, 3))
    cloud = RadarSimL2().simulate(pose, fps=10)
    np.testing.assert_allclose(cloud[:, :, 3], 0, atol=1e-6)

    with pytest.raises(ValueError, match="fps"):
        RadarSimL2().simulate(pose, fps=0)


def test_points_on_assumed_cylindrical_surface():
    pose = np.zeros((3, 25, 3))
    pose[:, 1, 2] = 1.0
    cloud = RadarSimL2(surface_radius_m=0.1).simulate(pose, fps=10)
    rings = cloud[0, :12, :3].reshape(3, 4, 3)

    np.testing.assert_allclose(
        np.linalg.norm(rings[:, :, :2], axis=-1),
        0.1,
        atol=1e-7,
    )
    np.testing.assert_allclose(
        rings[:, :, 2],
        np.broadcast_to(np.array([0, 0.5, 1])[:, None], (3, 4)),
        atol=1e-7,
    )


def test_ring_continuity_when_reference_changes():
    pose = np.zeros((3, 25, 3))
    for frame, z in enumerate((0.89, 0.90, 0.91)):
        pose[frame, 1] = [np.sqrt(1 - z * z), 0, z]

    cloud = RadarSimL2().simulate(pose, fps=10)
    jumps = np.linalg.norm(
        np.diff(cloud[:, 0, :3], axis=0), axis=-1
    )
    assert np.max(jumps) < 0.02
