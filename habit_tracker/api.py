from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status

from .api_schemas import (
    HabitCreate,
    HabitLogCreate,
    HabitLogResponse,
    HabitResponse,
    HabitStatsResponse,
    HabitUpdate,
)
from .domain import Habit, HabitLog
from .repositories import (
    InMemoryHabitLogRepository,
    InMemoryHabitRepository,
    SimpleIdGenerator,
)
from .services import HabitNotFoundError, HabitService, HabitValidationError


def create_habit_service() -> HabitService:
    habit_repo = InMemoryHabitRepository()
    log_repo = InMemoryHabitLogRepository()
    habit_id_gen = SimpleIdGenerator()
    log_id_gen = SimpleIdGenerator()
    return HabitService(
        habit_repo=habit_repo,
        log_repo=log_repo,
        habit_id_gen=habit_id_gen,
        log_id_gen=log_id_gen,
    )


habit_service = create_habit_service()


def get_habit_service() -> HabitService:
    return habit_service


router = APIRouter(prefix="/habits", tags=["habits"])


@router.post(
    "",
    response_model=HabitResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_habit(
    payload: HabitCreate,
    service: HabitService = Depends(get_habit_service),
) -> Habit:
    try:
        habit = service.create_habit(
            name=payload.name,
            description=payload.description,
            category=payload.category,
            habit_type=payload.habit_type,
            target_value=payload.target_value,
            parent_id=payload.parent_id,
        )
        return habit
    except HabitValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get("", response_model=list[HabitResponse])
def list_habits(
    service: HabitService = Depends(get_habit_service),
) -> list[Habit]:
    return service.list_habits()


@router.get("/{habit_id}", response_model=HabitResponse)
def get_habit(
    habit_id: int,
    service: HabitService = Depends(get_habit_service),
) -> Habit:
    try:
        return service.get_habit(habit_id)
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.put("/{habit_id}", response_model=HabitResponse)
def update_habit(
    habit_id: int,
    payload: HabitUpdate,
    service: HabitService = Depends(get_habit_service),
) -> Habit:
    try:
        return service.update_habit(
            habit_id,
            name=payload.name,
            description=payload.description,
            category=payload.category,
            habit_type=payload.habit_type,
            target_value=payload.target_value,
            parent_id=payload.parent_id,
        )
    except HabitValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{habit_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_habit(
    habit_id: int,
    service: HabitService = Depends(get_habit_service),
) -> None:
    try:
        service.delete_habit(habit_id)
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{habit_id}/subhabits",
    response_model=HabitResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_subhabit(
    habit_id: int,
    payload: HabitCreate,
    service: HabitService = Depends(get_habit_service),
) -> Habit:
    try:
        return service.add_subhabit(
            parent_id=habit_id,
            name=payload.name,
            description=payload.description,
            category=payload.category,
            habit_type=payload.habit_type,
            target_value=payload.target_value,
        )
    except HabitValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{habit_id}/logs",
    response_model=HabitLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_log(
    habit_id: int,
    payload: HabitLogCreate,
    service: HabitService = Depends(get_habit_service),
) -> HabitLog:
    try:
        return service.add_log(
            habit_id=habit_id,
            log_date=payload.log_date,
            boolean_value=payload.boolean_value,
            numeric_value=payload.numeric_value,
        )
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (ValueError, HabitValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/{habit_id}/logs",
    response_model=list[HabitLogResponse],
)
def list_logs(
    habit_id: int,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    service: HabitService = Depends(get_habit_service),
) -> list[HabitLog]:
    try:
        return service.list_logs(
            habit_id,
            start_date=start_date,
            end_date=end_date,
        )
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{habit_id}/stats",
    response_model=HabitStatsResponse,
)
def get_stats(
    habit_id: int,
    service: HabitService = Depends(get_habit_service),
) -> HabitStatsResponse:
    try:
        stats = service.calculate_stats(habit_id)
        return HabitStatsResponse(
            total=stats.total,
            current_streak=stats.current_streak,
            average=stats.average,
        )
    except HabitNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


def create_app() -> FastAPI:
    app = FastAPI(title="Smart Habit Tracker API")
    app.include_router(router)
    return app


