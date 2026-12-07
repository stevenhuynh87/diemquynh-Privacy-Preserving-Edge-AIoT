"""Repeat the existing E0 L2 benchmark after an untimed warm-up."""

import argparse
import ctypes
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import median
from time import process_time

from sprint1_tools.benchmark_e0_latency import run


def _peak_process_ram_mib():
    """OS process peak since launch, including warm-up; not per-run RAM."""
    if sys.platform == "win32":
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.argtypes = []
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        handle = kernel32.GetCurrentProcess()
        if not psapi.GetProcessMemoryInfo(
            handle, ctypes.byref(counters), counters.cb
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.PeakWorkingSetSize / (1024 * 1024)

    if sys.platform.startswith("linux"):
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return None


def repeated_benchmark(input_dir, scene_config, output_dir, *, repeats=3):
    """Run one warm-up then >=3 repetitions with identical scene and inputs."""
    if repeats < 3:
        raise ValueError("At least three measured repetitions are required")
    target = Path(output_dir)
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {target}")
    target.mkdir(parents=True, exist_ok=True)

    warmup = target / "_warmup"
    try:
        run(input_dir, scene_config, warmup)
    finally:
        if warmup.exists():
            shutil.rmtree(warmup)

    rows = []
    for i in range(repeats):
        cpu_start = process_time()
        result = run(input_dir, scene_config, target / f"run_{i + 1:02d}")
        rows.append({
            "run": i + 1,
            "weighted_ms_per_frame_including_write": result["weighted_ms_per_frame"],
            "cpu_seconds_including_input_and_write": process_time() - cpu_start,
            "process_peak_ram_mib_since_launch": _peak_process_ram_mib(),
            "total_frames": result["total_frames"],
            "total_output_bytes": result["total_output_bytes"],
            "cuda_available": result["cuda_available"],
        })

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True,
        check=False, cwd=Path(__file__).resolve().parents[1],
    )
    summary = {
        "method": "One untimed full warm-up, followed by measured independent runs",
        "scope": (
            "L2 assumed cylindrical surface around skeleton bones "
            "(radius 0.05 m); input read excluded from wall-time per frame"
        ),
        "cpu_time_scope": "Whole run including input read and compressed write",
        "ram_scope": "Process peak since launch including warm-up, cumulative across runs",
        "commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_model": platform.processor() or "unknown",
        "input_dir": str(input_dir),
        "scene_config": str(scene_config),
        "runs": rows,
        "median_weighted_ms_per_frame": median(
            row["weighted_ms_per_frame_including_write"] for row in rows
        ),
    }
    (target / "repeated_benchmark.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--scene-config", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    summary = repeated_benchmark(
        args.input_dir, args.scene_config, args.output_dir,
        repeats=args.repeats,
    )
    for row in summary["runs"]:
        print(
            f"Run {row['run']}: "
            f"{row['weighted_ms_per_frame_including_write']:.3f} ms/frame; "
            f"CPU {row['cpu_seconds_including_input_and_write']:.3f} s; "
            f"peak RAM {row['process_peak_ram_mib_since_launch']} MiB"
        )
    print("Median:", summary["median_weighted_ms_per_frame"], "ms/frame")
    print("Saved:", args.output_dir / "repeated_benchmark.json")


if __name__ == "__main__":
    main()
