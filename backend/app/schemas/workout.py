from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WorkoutBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    duration_minutes: float = Field(..., gt=0)
    notes: str | None = None
    ai_summary: str | None = None


class WorkoutCreate(WorkoutBase):
    pass


class WorkoutRead(WorkoutBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class WorkoutSetBase(BaseModel):
    session_id: int
    timestamp: datetime | None = None
    exercise_name: str = Field(..., min_length=1, max_length=120)
    set_number: int = Field(..., ge=1)
    weight: float | None = Field(default=None, ge=0)
    weight_unit: str | None = Field(default=None, max_length=16)
    target_reps: int | None = Field(default=None, ge=0)
    actual_reps: int | None = Field(default=None, ge=0)
    created_from_text: bool = False


class WorkoutSetCreate(WorkoutSetBase):
    pass


class WorkoutSetRead(WorkoutSetBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class WorkoutSessionBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    user_timezone: str = Field(default="America/Los_Angeles", min_length=1, max_length=120)
    notes: str | None = None

    @field_validator("user_timezone")
    @classmethod
    def validate_user_timezone(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("user_timezone must not be blank")

        try:
            ZoneInfo(normalized)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("user_timezone must be a valid IANA timezone") from exc

        return normalized


class WorkoutSessionCreate(WorkoutSessionBase):
    title: str = Field(default="Workout Session", min_length=1, max_length=120)
    notes: str | None = None


class WorkoutSessionRead(WorkoutSessionBase):
    id: int
    created_at: datetime
    sets: list[WorkoutSetRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ParsedWorkoutEvent(BaseModel):
    exercise_name: str | None = None
    weight: float | None = None
    weight_unit: str | None = None
    target_reps: int | None = None
    actual_reps: int | None = None
    relative_date: str | None = None
    set_count: int | None = None
    reps_per_set: int | None = None
    intent: Literal[
        "log_set_plan",
        "complete_set",
        "log_completed_exercise_summary",
        "unknown",
    ]


class SessionEventResult(BaseModel):
    parsed_event: ParsedWorkoutEvent
    created_sets: list[WorkoutSetRead] = Field(default_factory=list)
    updated_set: WorkoutSetRead | None = None
    message: str


class ParseWorkoutRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text must not be blank")
        return normalized
