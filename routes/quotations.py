from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Quotation, QuotationComponentSnapshot, Bicycle
from pricing_engine import PricingEngine
from config import Config

quotations_bp = Blueprint("quotations", __name__, url_prefix="/quotations")

def _generate_quotation_number():
    year = datetime.utcnow().year
    count = Quotation.query.count() + 1
    return f"CPE-{year}-{count:04d}"

@quotations_bp.route("/")
def list_quotations():
    status_filter = request.args.get("status", "").strip()
    quotations = Quotation.query.order_by(Quotation.created_at.desc()).all()
    changed = False
    for q in quotations:
        before = q.status
        q.refresh_status()
        if q.status != before:
            changed = True
    if changed:
        db.session.commit()
    if status_filter:
        quotations = [q for q in quotations if q.status == status_filter]
    return render_template("quotations/list.html", quotations=quotations, status_filter=status_filter)

@quotations_bp.route("/new", methods=["GET", "POST"])
def new_quotation():
    bicycles = Bicycle.query.filter_by(is_active=True).order_by(Bicycle.name).all()

    if request.method == "POST":
        bicycle = Bicycle.query.get_or_404(int(request.form["bicycle_id"]))
        quantity = int(request.form["quantity"])
        discount_percent = float(request.form.get("discount_percent") or 0)
        tax_percent = float(request.form.get("tax_percent") or Config.DEFAULT_TAX_PERCENT)

        breakdown = PricingEngine.calculate_final_price(
            bicycle, quantity=quantity,
            manual_discount_percent=discount_percent,
            tax_percent=tax_percent,
        )

        quotation = Quotation(
            quotation_number=_generate_quotation_number(),
            bicycle_id=bicycle.id,
            customer_name=request.form["customer_name"].strip(),
            customer_email=request.form.get("customer_email", "").strip(),
            quantity=quantity,
            parts_cost_snapshot=breakdown["parts_cost"],
            labor_cost_snapshot=breakdown["labor_cost"],
            markup_percent_snapshot=breakdown["markup_percent"],
            discount_percent=breakdown["total_discount_percent"],
            tax_percent=tax_percent,
            unit_price_snapshot=breakdown["unit_price_after_discount"],
            total_price=breakdown["grand_total"],
            valid_until=datetime.utcnow() + timedelta(days=Config.QUOTATION_VALIDITY_DAYS),
        )
        db.session.add(quotation)
        db.session.flush()  
        for bc in bicycle.components:
            db.session.add(QuotationComponentSnapshot(
                quotation_id=quotation.id,
                component_name=bc.component.name,
                component_category=bc.component.category,
                unit_price_at_time=bc.component.current_price,
                quantity=bc.quantity,
            ))
        db.session.commit()
        flash(f"Quotation {quotation.quotation_number} generated.", "success")
        return redirect(url_for("quotations.detail", quotation_id=quotation.id))
    return render_template("quotations/form.html", bicycles=bicycles)

@quotations_bp.route("/<int:quotation_id>")
def detail(quotation_id):
    quotation = Quotation.query.get_or_404(quotation_id)
    quotation.refresh_status()
    db.session.commit()
    return render_template("quotations/detail.html", quotation=quotation)

@quotations_bp.route("/<int:quotation_id>/status", methods=["POST"])
def update_status(quotation_id):
    quotation = Quotation.query.get_or_404(quotation_id)
    new_status = request.form["status"]
    if new_status in ("Accepted", "Rejected") and quotation.is_expired():
        flash("Cannot accept/reject an expired quotation. Generate a new one.", "danger")
    else:
        quotation.status = new_status
        db.session.commit()
        flash(f"Quotation marked as {new_status}.", "success")
    return redirect(url_for("quotations.detail", quotation_id=quotation.id))
