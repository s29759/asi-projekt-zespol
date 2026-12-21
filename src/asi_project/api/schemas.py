from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_failure: NonNegativeInt = Field(alias="Call Failure")
    complains: NonNegativeInt = Field(alias="Complains")
    subscription_length: NonNegativeInt = Field(alias="Subscription Length")
    charge_amount: NonNegativeInt = Field(alias="Charge Amount")
    seconds_of_use: NonNegativeInt = Field(alias="Seconds of Use")
    frequency_of_use: NonNegativeInt = Field(alias="Frequency of use")
    frequency_of_sms: NonNegativeInt = Field(alias="Frequency of SMS")
    distinct_called_numbers: NonNegativeInt = Field(alias="Distinct Called Numbers")
    age_group: NonNegativeInt = Field(alias="Age Group")
    tariff_plan: NonNegativeInt = Field(alias="Tariff Plan")
    status: NonNegativeInt = Field(alias="Status")
    age: NonNegativeInt = Field(alias="Age")


class PredictResponse(BaseModel):
    label: Literal[0, 1]
    churn_probability: float = Field(ge=0, le=1)
    model_version: str
