from pathlib import Path

import numpy as np
import pytest

from eval.latency import benchmark


def renderer(data, scene, output_path):
    np.savez_compressed(output_path, thermal=data + scene["offset"])


def clips():
    return [
        (f"synthetic_{i}", i + 3, np.ones((i + 3, 24, 32)))
        for i in range(5)
    ]


def test_benchmark_writes_and_measures_five_clips(tmp_path):
    result = benchmark(renderer, clips(), {"offset": 2}, tmp_path)

    assert result["scene_count"] == 1
    assert result["total_frames"] == 25
    assert len(result["clips"]) == 5
    assert result["total_output_bytes"] > 0

    for row in result["clips"]:
        path = Path(row["output_file"])
        assert path.stat().st_size == row["output_bytes"]
        assert row["ms_per_frame_including_write"] >= 0
        with np.load(path, allow_pickle=False) as data:
            assert data["thermal"].shape == (
                row["frames"], 24, 32
            )
            assert np.all(data["thermal"] == 3)


def test_benchmark_refuses_overwrite(tmp_path):
    existing = tmp_path / "synthetic_0.npz"
    existing.write_bytes(b"existing")

    with pytest.raises(FileExistsError):
        benchmark(renderer, clips(), {"offset": 2}, tmp_path)

    assert existing.read_bytes() == b"existing"


def test_benchmark_requires_five_clips(tmp_path):
    with pytest.raises(ValueError, match="five clips"):
        benchmark(renderer, clips()[:4], {"offset": 2}, tmp_path)


def test_repeated_benchmark_warms_up_and_keeps_three_runs(tmp_path):
    import json

    from sprint1_tools.benchmark_e0_repeated import repeated_benchmark
    from sprint1_tools.run_e0_pilot import CLIPS

    inputs = tmp_path / "inputs"
    inputs.mkdir()
    for name, _ in CLIPS:
        joints = np.zeros((3, 25, 3), dtype=float)
        joints[:, :, 0] = np.arange(25) / 100
        joints[:, :, 1] = np.arange(25) / 100
        np.savez_compressed(
            inputs / f"{name}.npz", joints_camera_m=joints,
            tracking_state=np.full((3, 25), 2),
        )
    scene = tmp_path / "scene.json"
    scene.write_text(json.dumps({"scene": {
        "fps_assumed_from_rgb_metadata": 30,
        "x_bounds_m": [-1, 1], "y_bounds_m": [-1, 1],
        "sensor_origin_camera_xyz_m": [0, 0, 0],
        "thermal_background_arbitrary": 22,
        "thermal_person_arbitrary": 30,
        "thermal_noise_std_arbitrary": 0.2,
    }}), encoding="utf-8")

    result = repeated_benchmark(inputs, scene, tmp_path / "output")
    assert len(result["runs"]) == 3
    assert not (tmp_path / "output" / "_warmup").exists()
    assert result["commit"]
    assert "cylindrical surface" in result["scope"]
    assert all(row["total_frames"] == 15 for row in result["runs"])
    assert all(row["total_output_bytes"] > 0 for row in result["runs"])
    assert all(row["process_peak_ram_mib_since_launch"] is not None
               for row in result["runs"])
    for i in range(1, 4):
        assert len(list((tmp_path / "output" / f"run_{i:02d}").glob("*.npz"))) == 5
