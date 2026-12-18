"""Background task execution using a pool of separate worker processes."""

import asyncio
from concurrent.futures import ProcessPoolExecutor
from typing import Any
from app.config import MAX_WORKERS, RESULTS_DIR, ensure_directories
from app.database import SessionLocal
from app.repositories import TaskRunRepository
from app.tasks.registry import TASK_REGISTRY

_executor: ProcessPoolExecutor | None = None


def start_executor() -> None:
    """Initialize the shared ProcessPoolExecutor for background tasks."""
    global _executor
    ensure_directories()
    if _executor is None:
        _executor = ProcessPoolExecutor(max_workers=MAX_WORKERS)


def shutdown_executor() -> None:
    """Gracefully shut down the shared ProcessPoolExecutor."""
    global _executor
    if _executor is not None:
        _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None


async def execute_task_in_background(
    run_id: int, task_type: str, validated_params: dict[str, Any]
) -> None:
    """Run a task solver in a separate process and update the database.

    Args:
        run_id: Primary key of the TaskRun record.
        task_type: Registered task identifier.
        validated_params: Parameter dictionary validated by Pydantic.
    """
    task_def = TASK_REGISTRY[task_type]

    with SessionLocal() as db:
        repo = TaskRunRepository(db)
        repo.set_running(run_id)

    loop = asyncio.get_running_loop()
    try:
        if _executor is None:
            start_executor()
        assert _executor is not None
        raw_result, file_path = await loop.run_in_executor(
            _executor,
            task_def.solver,
            validated_params,
            str(RESULTS_DIR),
            run_id,
        )
        validated_result = task_def.result_model.model_validate(raw_result)
        with SessionLocal() as db:
            repo = TaskRunRepository(db)
            repo.set_completed(
                run_id=run_id,
                result_json=validated_result.model_dump_json(),
                file_path=file_path,
            )
    except Exception as exc:  # noqa: BLE001
        with SessionLocal() as db:
            repo = TaskRunRepository(db)
            repo.set_failed(run_id=run_id, error_message=str(exc))
