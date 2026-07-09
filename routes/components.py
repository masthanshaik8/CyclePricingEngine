from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Component

components_bp = Blueprint("components", __name__, url_prefix="/components")

@components_bp.route("/")
def list_components():
    query = Component.query

    search_term = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    supplier = request.args.get("supplier", "").strip()
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)

    if search_term:
        query = query.filter(
            db.or_(
                Component.name.ilike(f"%{search_term}%"),
                Component.sku.ilike(f"%{search_term}%"),
            )
        )
    if category:
        query = query.filter(Component.category == category)
    if supplier:
        query = query.filter(Component.supplier == supplier)
    if min_price is not None:
        query = query.filter(Component.current_price >= min_price)
    if max_price is not None:
        query = query.filter(Component.current_price <= max_price)

    components = query.order_by(Component.category, Component.name).all()

    categories = [c[0] for c in db.session.query(Component.category).distinct()]
    suppliers = [s[0] for s in db.session.query(Component.supplier).distinct()]

    return render_template(
        "components/list.html",
        components=components,
        categories=categories,
        suppliers=suppliers,
        filters={
            "q": search_term, "category": category, "supplier": supplier,
            "min_price": min_price, "max_price": max_price,
        },
    )

@components_bp.route("/new", methods=["GET", "POST"])
def new_component():
    if request.method == "POST":
        component = Component(
            name=request.form["name"].strip(),
            sku=request.form["sku"].strip().upper(),
            category=request.form["category"],
            supplier=request.form["supplier"].strip(),
            current_price=float(request.form["current_price"]),
        )
        db.session.add(component)
        db.session.commit()
        flash(f"Component '{component.name}' created.", "success")
        return redirect(url_for("components.list_components"))

    return render_template("components/form.html", component=None)


@components_bp.route("/<int:component_id>/edit", methods=["GET", "POST"])
def edit_component(component_id):
    component = Component.query.get_or_404(component_id)

    if request.method == "POST":
        component.name = request.form["name"].strip()
        component.category = request.form["category"]
        component.supplier = request.form["supplier"].strip()

        new_price = float(request.form["current_price"])
        reason = request.form.get("reason", "").strip() or "Manual update via admin form"

        component.update_price(new_price, reason=reason)

        db.session.commit()
        flash(f"Component '{component.name}' updated.", "success")
        return redirect(url_for("components.list_components"))

    return render_template("components/form.html", component=component)


@components_bp.route("/<int:component_id>/history")
def component_history(component_id):
    component = Component.query.get_or_404(component_id)
    return render_template("components/history.html", component=component)


@components_bp.route("/<int:component_id>/delete", methods=["POST"])
def delete_component(component_id):
    component = Component.query.get_or_404(component_id)
    db.session.delete(component)
    db.session.commit()
    flash(f"Component '{component.name}' deleted.", "info")
    return redirect(url_for("components.list_components"))
