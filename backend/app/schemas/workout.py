from pydantic import BaseModel, ConfigDict, Field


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
