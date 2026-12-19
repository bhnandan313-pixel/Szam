from flask import Blueprint, request, jsonify

from services import project_store
from services.auth_service import get_current_user, public_user

billing_bp = Blueprint("billing", __name__)

PLANS = [
    {"id": "free", "name": "Free", "price_monthly": 0, "credits": 100,
     "tagline": "For trying things out",
     "features": ["100 credits / month", "Template + AI generation", "Community support"]},
    {"id": "pro", "name": "Pro", "price_monthly": 20, "credits": 2000,
     "tagline": "For builders & freelancers",
     "features": ["2,000 credits / month", "Bring your own API keys", "Copilot + GitHub + Supabase connect", "Priority generation"]},
    {"id": "team", "name": "Team", "price_monthly": 50, "credits": 5000,
     "tagline": "For teams shipping together",
     "features": ["5,000 credits / month", "Everything in Pro", "Shared projects", "Priority support"]},
]


@billing_bp.get("/billing/plans")
def plans():
    return jsonify({"success": True, "plans": PLANS})


@billing_bp.get("/billing/usage")
def usage():
    user = get_current_user()
    if user is None:
        return jsonify({"success": False, "message": "Login required."}), 401
    return jsonify({
        "success": True,
        "user": public_user(user),
        "usage": project_store.get_usage(user["id"], limit=50),
        "plans": PLANS,
    })


@billing_bp.post("/billing/upgrade")
def upgrade():
    """Mock checkout: switches plan and grants the plan's credits.

    Wire a real payment provider (Stripe/Razorpay) webhook here in
    production; the credit ledger (usage_events) already records grants.
    """
    user = get_current_user()
    if user is None:
        return jsonify({"success": False, "message": "Login required."}), 401
    data = request.get_json(silent=True) or {}
    plan_id = (data.get("plan") or "").strip().lower()
    plan = next((p for p in PLANS if p["id"] == plan_id), None)
    if not plan:
        return jsonify({"success": False, "message": "Unknown plan."}), 400

    project_store.update_user(user["id"], plan=plan["id"])
    updated = project_store.add_credits(
        user["id"], plan["credits"], action="plan_grant",
        detail=f"{plan['name']} plan credits (mock checkout)",
    )
    return jsonify({"success": True, "user": public_user(updated), "plan": plan,
                    "message": f"Upgraded to {plan['name']} — {plan['credits']} credits added (demo checkout)."})
