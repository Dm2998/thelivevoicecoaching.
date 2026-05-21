from flask import Blueprint, jsonify

from speakflow.config import OPENAI_MODEL
from speakflow.utils import now_iso

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    return jsonify({
        "ok": True,
        "time": now_iso(),
        "model": OPENAI_MODEL,
    })


@health_bp.get("/templates")
def templates():
    return jsonify({
        "modes": ["coach", "mock_interview", "meeting", "practice"],
        "templates": [
            "job_interview",
            "customer_service",
            "software_developer",
            "sales_call",
            "university_presentation",
            "immigration_visa",
            "daily_conversation",
        ],
        "correction_levels": ["soft", "normal", "strict"],
    })