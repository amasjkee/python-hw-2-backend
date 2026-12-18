"""Registry mapping task names to input/result schemas and solvers."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field

from app.tasks.solvers import solve_dummy_compute, solve_monte_carlo_pi


class DummyComputeInput(BaseModel):
    """Input parameters for the test dummy_compute task."""

    duration_seconds: float = Field(
        default=5.0,
        ge=1.0,
        le=60.0,
        description="Number of seconds to run useless CPU computations.",
    )


class DummyComputeResult(BaseModel):
    """Result schema for the dummy_compute task."""

    requested_seconds: float
    elapsed_seconds: float
    iterations: int
    checksum: float


class MonteCarloPiInput(BaseModel):
    """Input parameters for the long-running Monte Carlo pi estimation task."""

    samples: int = Field(
        default=25_000_000,
        ge=1_000_000,
        le=100_000_000,
        description="Number of random points (25M typically takes ~5-8 sec).",
    )
    seed: int = Field(
        default=42,
        description="Random seed for reproducible simulation.",
    )


class MonteCarloPiResult(BaseModel):
    """Result schema for the Monte Carlo pi estimation task."""

    samples: int
    inside_circle: int
    pi_estimate: float
    abs_error: float
    elapsed_seconds: float


@dataclass(frozen=True)
class TaskDefinition:
    """Complete definition of a task type: schemas and solver function."""

    name: str
    description: str
    input_model: type[BaseModel]
    result_model: type[BaseModel]
    solver: Callable[[dict[str, Any], str, int], tuple[dict[str, Any], str]]


TASK_REGISTRY: dict[str, TaskDefinition] = {
    "dummy_compute": TaskDefinition(
        name="dummy_compute",
        description=(
            "Test task that performs useless CPU computations for a "
            "user-specified number of seconds."
        ),
        input_model=DummyComputeInput,
        result_model=DummyComputeResult,
        solver=solve_dummy_compute,
    ),
    "monte_carlo_pi": TaskDefinition(
        name="monte_carlo_pi",
        description=(
            "Long-running task (5+ seconds) that estimates pi via Monte Carlo "
            "sampling and writes a convergence report file."
        ),
        input_model=MonteCarloPiInput,
        result_model=MonteCarloPiResult,
        solver=solve_monte_carlo_pi,
    ),
}
