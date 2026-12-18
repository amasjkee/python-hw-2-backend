"""Computational solvers executed in separate worker processes."""

import json
import math
import random
import time
from pathlib import Path
from typing import Any


def solve_dummy_compute(
    params: dict[str, Any], output_dir: str, run_id: int
) -> tuple[dict[str, Any], str]:
    """Perform useless CPU work for a user-specified duration in seconds.

    Args:
        params: Validated input dictionary containing ``duration_seconds``.
        output_dir: Directory where the result file should be written.
        run_id: Unique identifier of the task run.

    Returns:
        Tuple of (result dictionary, path to the generated result file).
    """
    duration = float(params["duration_seconds"])
    start = time.perf_counter()
    iterations = 0
    accumulator = 0.0

    while (time.perf_counter() - start) < duration:
        for i in range(1, 5000):
            accumulator += math.sin(i) * math.cos(i)
        iterations += 5000

    elapsed = round(time.perf_counter() - start, 3)
    result = {
        "requested_seconds": duration,
        "elapsed_seconds": elapsed,
        "iterations": iterations,
        "checksum": round(accumulator, 6),
    }

    file_path = Path(output_dir) / f"run_{run_id}_dummy_compute.json"
    file_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return result, str(file_path)


def solve_monte_carlo_pi(
    params: dict[str, Any], output_dir: str, run_id: int
) -> tuple[dict[str, Any], str]:
    """Estimate pi via Monte Carlo sampling over a large number of points.

    Args:
        params: Validated input dictionary with ``samples`` and ``seed``.
        output_dir: Directory where the report file should be written.
        run_id: Unique identifier of the task run.

    Returns:
        Tuple of (result dictionary, path to the generated report file).
    """
    samples = int(params["samples"])
    seed = int(params["seed"])
    rng = random.Random(seed)

    start = time.perf_counter()
    inside = 0
    checkpoints: list[str] = []
    step = max(samples // 10, 1)

    for idx in range(1, samples + 1):
        x = rng.random()
        y = rng.random()
        if x * x + y * y <= 1.0:
            inside += 1
        if idx % step == 0:
            approx = 4.0 * inside / idx
            checkpoints.append(f"samples={idx}, pi_estimate={approx:.6f}")

    elapsed = round(time.perf_counter() - start, 3)
    pi_estimate = 4.0 * inside / samples
    abs_error = abs(pi_estimate - math.pi)

    result = {
        "samples": samples,
        "inside_circle": inside,
        "pi_estimate": round(pi_estimate, 6),
        "abs_error": round(abs_error, 6),
        "elapsed_seconds": elapsed,
    }

    report_lines = [
        f"Monte Carlo Pi Estimation (run_id={run_id})",
        f"Samples: {samples}",
        f"Seed: {seed}",
        f"Estimated pi: {pi_estimate:.6f}",
        f"Absolute error: {abs_error:.6f}",
        f"Elapsed seconds: {elapsed}",
        "",
        "Convergence checkpoints:",
        *checkpoints,
    ]
    file_path = Path(output_dir) / f"run_{run_id}_monte_carlo_pi.txt"
    file_path.write_text("\n".join(report_lines), encoding="utf-8")
    return result, str(file_path)
