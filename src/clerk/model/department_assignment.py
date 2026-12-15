from pydantic import BaseModel, Field


class DepartmentAssignment(BaseModel):
    department: str | None = Field(
        default=None,
        description=(
            "The exact name of one supplied department, or null if the evidence "
            "does not clearly support an assignment."
        ),
    )