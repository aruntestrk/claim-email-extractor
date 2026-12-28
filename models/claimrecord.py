from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ClaimRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claim_type: Literal["motor", "home", "travel", "other"]
    policy_number: str = Field(min_length=1)
    incident_date: date
    report_date: date
    description: str = Field(min_length=1)
    amount: float | None = Field(default=None, ge=0)
    late_report: bool | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "ClaimRecord":
        if self.incident_date > self.report_date:
            raise ValueError("incident_date cannot be after report_date")
        is_late = (self.report_date - self.incident_date).days > 30
        if self.late_report != is_late:
            raise ValueError("late_report must be true only when the claim is reported more than 30 days after the incident")
        return self
