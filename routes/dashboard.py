from flask import Blueprint, render_template
from models import Component, Bicycle, Quotation, ComponentPriceHistory
from pricing_engine import PricingEngine
from extensions import db

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/")


@dashboard_bp.route("/")
def index():
    total_components = Component.query.count()
    total_bicycles = Bicycle.query.count()
    total_quotations = Quotation.query.count()

    pending_quotations = Quotation.query.filter_by(status="Pending").all()
    pipeline_value = round(sum(q.total_price for q in pending_quotations), 2)

    bicycles = Bicycle.query.filter_by(is_active=True).all()
    priced = [PricingEngine.calculate_final_price(b, quantity=1) for b in bicycles]
    avg_bicycle_price = round(sum(p["unit_price_after_discount"] for p in priced) / len(priced), 2) if priced else 0

    low_margin_bicycles = [
        {"bicycle": b, "margin": PricingEngine.calculate_final_price(b, 1)["margin_percent"]}
        for b in bicycles if PricingEngine.is_low_margin(b)
    ]

    top_components = Component.query.order_by(Component.current_price.desc()).limit(5).all()

    recent_price_changes = (
        ComponentPriceHistory.query.order_by(ComponentPriceHistory.changed_at.desc()).limit(8).all()
    )

    category_counts = (
        db.session.query(Bicycle.category, db.func.count(Bicycle.id))
        .group_by(Bicycle.category).all()
    )

    return render_template(
        "dashboard.html",
        total_components=total_components,
        total_bicycles=total_bicycles,
        total_quotations=total_quotations,
        pipeline_value=pipeline_value,
        avg_bicycle_price=avg_bicycle_price,
        low_margin_bicycles=low_margin_bicycles,
        top_components=top_components,
        recent_price_changes=recent_price_changes,
        category_counts=category_counts,
    )
