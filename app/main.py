"""FastAPI application entry point and HTTP API endpoints."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.auth import authenticate_user, get_current_user, issue_token
from app.database import Base, engine, get_db
from app.models import User
from app.repositories import TaskRunRepository
from app.schemas import (
    LoginRequest,
    TaskRunCreate,
    TaskRunDetail,
    TaskRunSummary,
    TaskTypeInfo,
    TokenResponse,
)
from app.tasks.registry import TASK_REGISTRY
from app.worker import (
    execute_task_in_background,
    shutdown_executor,
    start_executor,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Create DB tables and manage the background worker process pool."""
    Base.metadata.create_all(bind=engine)
    start_executor()
    try:
        yield
    finally:
        shutdown_executor()


app = FastAPI(
    title="Async Task Runner Backend",
    description="FastAPI + SQLAlchemy 2.0 backend for background tasks.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
def login(
    payload: LoginRequest, db: Session = Depends(get_db)
) -> TokenResponse:
    """Authenticate a user and return a time-limited Bearer token."""
    user = authenticate_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )
    token_obj = issue_token(db, user)
    return TokenResponse(
        access_token=token_obj.token,
        expires_at=token_obj.expires_at,
    )


@app.get("/tasks", response_model=list[TaskTypeInfo], tags=["Tasks"])
def list_task_types(
    _current_user: User = Depends(get_current_user),
) -> list[TaskTypeInfo]:
    """Return all available task types along with input and result schemas."""
    return [
        TaskTypeInfo(
            name=task_def.name,
            description=task_def.description,
            input_schema=task_def.input_model.model_json_schema(),
            result_schema=task_def.result_model.model_json_schema(),
        )
        for task_def in TASK_REGISTRY.values()
    ]


@app.post(
    "/runs",
    response_model=TaskRunSummary,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Runs"],
)
def launch_task(
    payload: TaskRunCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRunSummary:
    """Validate task parameters, create a run, and start it in background."""
    task_def = TASK_REGISTRY.get(payload.task_type)
    if task_def is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown task type: '{payload.task_type}'.",
        )
    try:
        validated = task_def.input_model.model_validate(payload.params)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc

    repo = TaskRunRepository(db)
    run = repo.create_run(
        user_id=current_user.id,
        task_type=task_def.name,
        params_json=validated.model_dump_json(),
    )
    background_tasks.add_task(
        execute_task_in_background,
        run.id,
        task_def.name,
        validated.model_dump(),
    )
    return TaskRunSummary.model_validate(run)


@app.get("/runs", response_model=list[TaskRunSummary], tags=["Runs"])
def list_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskRunSummary]:
    """Return all task runs launched by the authenticated user."""
    repo = TaskRunRepository(db)
    runs = repo.list_by_user(current_user.id)
    return [TaskRunSummary.model_validate(run) for run in runs]


@app.get("/runs/{run_id}", response_model=TaskRunDetail, tags=["Runs"])
def get_run_detail(
    run_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskRunDetail:
    """Return status, result, or error description for the user's task run."""
    repo = TaskRunRepository(db)
    run = repo.get_by_id_for_user(run_id, current_user.id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task run not found.",
        )

    result_data = None
    file_path = None
    download_url = None
    if run.result is not None:
        result_data = json.loads(run.result.result_json)
        file_path = run.result.file_path
        if file_path is not None:
            download_url = f"/runs/{run.id}/download"

    return TaskRunDetail(
        id=run.id,
        task_type=run.task_type,
        status=run.status,
        params=json.loads(run.params_json),
        created_at=run.created_at,
        finished_at=run.finished_at,
        error_message=run.error_message,
        result=result_data,
        result_file_path=file_path,
        download_url=download_url,
    )


@app.get("/runs/{run_id}/download", tags=["Runs"])
def download_run_result(
    run_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Download the result file produced by a completed task run."""
    repo = TaskRunRepository(db)
    run = repo.get_by_id_for_user(run_id, current_user.id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task run not found.",
        )
    if run.result is None or not run.result.file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result file is not available for this run.",
        )
    path = Path(run.result.file_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result file not found on disk.",
        )
    return FileResponse(path=path, filename=path.name)
