from pydantic import BaseModel, Field
from typing import Optional


class EmailSignature(BaseModel):
    phone_numbers: list[str] = Field(
        default_factory=list,
        description="All unique phone numbers in original format"
    )

    job_title: Optional[str] = Field(
        default=None,
        description="Official job title"
    )

    seniority: Optional[str] = Field(
        default=None,
        description="Professional seniority level identifiable from the stated job title"
    )

    company: Optional[str] = Field(
        default=None,
        description="Primary employer or organization"
    )

    department: Optional[str] = Field(
        default=None,
        description="Department or business division"
    )

    team: Optional[str] = Field(
        default=None,
        description="Specific team or subdepartment"
    )

    office_location: Optional[str] = Field(
        default=None,
        description="Explicitly stated office location"
    )

    addresses: list[str] = Field(
        default_factory=list,
        description="Physical or corporate mailing addresses"
    )

    websites: list[str] = Field(
        default_factory=list,
        description="All unique URLs including social media and professional profiles"
    )
    
    slack_handles: Optional[str] = Field(
        default=None,
        description="Slack workspace handles or usernames"
    )
