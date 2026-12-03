from flask import Blueprint
from werkzeug.wrappers import Response

from app.services.diabetes_risk_service import DiabetesRiskService
from app.utils.auth import role_required
from app.utils.responses import success_response
from app.utils.validation import parse_json_object

diabetes_risk_blueprint = Blueprint("diabetes_risk", __name__)
diabetes_risk_service = DiabetesRiskService()


@diabetes_risk_blueprint.post("/patients/me/diabetes-risk")
@role_required("patient")
def assess_diabetes_risk() -> tuple[Response, int]:
    assessment = diabetes_risk_service.assess(parse_json_object())
    return success_response({"assessment": assessment})
