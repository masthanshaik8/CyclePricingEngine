from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Bicycle, BicycleComponent, Component
from pricing_engine import PricingEngine

bicycles_bp = Blueprint("bicycles", __name__, url_prefix="/bicycles")


@bicycles_bp.route("/")
def list_bicycles():
    query = Bicycle.query

    search_term = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)

    if search_term:
        query = query.filter(
            db.or_(
                Bicycle.name.ilike(f"%{search_term}%"),
                Bicycle.model_code.ilike(f"%{search_term}%"),
            )
        )
    if category:
        query = query.filter(Bicycle.category == category)

    bicycles = query.order_by(Bicycle.name).all()

    results = []
    for b in bicycles:
        breakdown = PricingEngine.calculate_final_price(b, quantity=1)
        unit_price = breakdown["unit_price_after_discount"]
        if min_price is not None and unit_price < min_price:
            continue
        if max_price is not None and unit_price > max_price:
            continue
        results.append({"bicycle": b, "price": unit_price, "margin": breakdown["margin_percent"]})

    categories = [c[0] for c in db.session.query(Bicycle.category).distinct()]

    return render_template(
        "bicycles/list.html",
        results=results,
        categories=categories,
        filters={"q": search_term, "category": category, "min_price": min_price, "max_price": max_price},
    )


@bicycles_bp.route("/new", methods=["GET", "POST"])
def new_bicycle():
    if request.method == "POST":
        bicycle = Bicycle(
            name=request.form["name"].strip(),
            model_code=request.form["model_code"].strip().upper(),
            category=request.form["category"],
            labor_cost=float(request.form["labor_cost"]),
            markup_percent=float(request.form["markup_percent"]),
        )
        db.session.add(bicycle)
        db.session.commit()
        flash(f"Bicycle configuration '{bicycle.name}' created. Now add components to it.", "success")
        return redirect(url_for("bicycles.detail", bicycle_id=bicycle.id))

    return render_template("bicycles/form.html", bicycle=None)


@bicycles_bp.route("/<int:bicycle_id>")
def detail(bicycle_id):
    
    bicycle = Bicycle.query.get_or_404(bicycle_id)
    breakdown = PricingEngine.calculate_final_price(bicycle, quantity=1)
    component_breakdown = PricingEngine.get_component_breakdown(bicycle)
    all_components = Component.query.order_by(Component.category, Component.name).all()
    used_component_ids = {bc.component_id for bc in bicycle.components}

    return render_template(
        "bicycles/detail.html",
        bicycle=bicycle,
        breakdown=breakdown,
        component_breakdown=component_breakdown,
        all_components=all_components,
        used_component_ids=used_component_ids,
    )


@bicycles_bp.route("/<int:bicycle_id>/add-component", methods=["POST"])
def add_component(bicycle_id):
    bicycle = Bicycle.query.get_or_404(bicycle_id)
    component_id = int(request.form["component_id"])
    quantity = int(request.form["quantity"])

    existing = BicycleComponent.query.filter_by(
        bicycle_id=bicycle.id, component_id=component_id
    ).first()

    if existing:
        existing.quantity = quantity  
        flash("Component quantity updated.", "info")
    else:
        db.session.add(BicycleComponent(bicycle_id=bicycle.id, component_id=component_id, quantity=quantity))
        flash("Component added to configuration.", "success")

    db.session.commit()
    return redirect(url_for("bicycles.detail", bicycle_id=bicycle.id))


@bicycles_bp.route("/<int:bicycle_id>/remove-component/<int:bc_id>", methods=["POST"])
def remove_component(bicycle_id, bc_id):
    bc = BicycleComponent.query.get_or_404(bc_id)
    db.session.delete(bc)
    db.session.commit()
    flash("Component removed from configuration.", "info")
    return redirect(url_for("bicycles.detail", bicycle_id=bicycle_id))
