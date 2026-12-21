import pytest
from pydantic import ValidationError

from asi_project.api.schemas import PredictRequest, PredictResponse


@pytest.fixture
def payload():
    return {
        "Call Failure": 25,
        "Complains": 0,
        "Subscription Length": 38,
        "Charge Amount": 3,
        "Seconds of Use": 15140,
        "Frequency of use": 225,
        "Frequency of SMS": 54,
        "Distinct Called Numbers": 32,
        "Age Group": 3,
        "Tariff Plan": 1,
        "Status": 1,
        "Age": 30,
    }


def test_request_preserves_model_column_names(payload):
    request = PredictRequest.model_validate(payload)
    assert request.model_dump(by_alias=True) == payload


def test_request_rejects_missing_feature(payload):
    del payload["Age"]
    with pytest.raises(ValidationError):
        PredictRequest.model_validate(payload)


@pytest.mark.parametrize(
    "changes",
    [{"Age": "30"}, {"Age": -1}, {"Customer Value": 830.6}, {"Churn": 0}],
)
def test_request_rejects_invalid_input(payload, changes):
    with pytest.raises(ValidationError):
        PredictRequest.model_validate({**payload, **changes})


def test_response_rejects_invalid_probability():
    with pytest.raises(ValidationError):
        PredictResponse(label=1, churn_probability=1.1, model_version="test")
