from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ClaimRecord(BaseModel):
    claim_type: Literal["motor", "home", "travel", "other"]
    policy_number: str = Field(min_length=1)
    incident_date: date
    report_date: date
    description: str = Field(min_length=1)
    amount: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def check_dates(self) -> "ClaimRecord":
        if self.incident_date > self.report_date:
            raise ValueError("incident_date cannot be after report_date")
        return self