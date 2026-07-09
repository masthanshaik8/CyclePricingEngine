import random
from datetime import datetime, timedelta
from app import create_app
from extensions import db
from models import (
    Component, Bicycle, BicycleComponent, Quotation,
    QuotationComponentSnapshot, ComponentPriceHistory
)
from pricing_engine import PricingEngine

app = create_app()

CATEGORIES = {
    "frame": ["Alloy Sport Frame", "Carbon Race Frame", "Steel Trail Frame", "Aluminum City Frame"],
    "wheel": ["26-inch Alloy Wheel", "27.5-inch MTB Wheel", "700c Road Wheel", "20-inch Kids Wheel"],
    "brake": ["Dual-Pivot Rim Brake", "Hydraulic Disc Brake", "Mechanical Disc Brake", "V-Brake Set"],
    "gear": ["7-Speed Gear Set", "18-Speed Gear Set", "21-Speed Gear Set", "Single Speed Hub"],
    "seat": ["Cushioned City Seat", "Race Saddle", "MTB Gel Saddle", "Kids Comfort Seat"],
    "handlebar": ["Flat MTB Handlebar", "Drop Road Handlebar", "Riser City Handlebar"],
    "pedal": ["Platform Pedal Pair", "Clipless Pedal Pair", "BMX Pedal Pair"],
    "chain": ["Standard Chain", "Reinforced MTB Chain", "Lightweight Race Chain"],
    "tire": ["26-inch Off-road Tire", "700c Slick Tire", "20-inch Kids Tire", "Puncture-Resist Tire"],
}

SUPPLIERS = ["Shimano India", "TATA Cycle Parts", "Hero Components", "Continental Supplies", "SRAM Distributors"]

BASE_PRICE_RANGE = {
    "frame": (3500, 9000), "wheel": (1200, 3200), "brake": (600, 2500),
    "gear": (1500, 5000), "seat": (300, 1200), "handlebar": (400, 1500),
    "pedal": (250, 900), "chain": (200, 700), "tire": (350, 1400),
}

BICYCLE_TEMPLATES = [
    ("Trailblazer X1", "mountain", "TBX1"),
    ("Trailblazer X2 Pro", "mountain", "TBX2P"),
    ("CityGlide Comfort", "hybrid", "CGC01"),
    ("CityGlide Deluxe", "hybrid", "CGD02"),
    ("RoadRunner Sprint", "road", "RRS01"),
    ("RoadRunner Elite Carbon", "road", "RREC1"),
    ("JuniorDash 16", "kids", "JD16"),
    ("JuniorDash 20", "kids", "JD20"),
    ("VoltRide E-Commuter", "electric", "VRE01"),
    ("VoltRide E-Trail", "electric", "VRE02"),
]

def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # ---- Components ----
        components_by_category = {}
        for category, names in CATEGORIES.items():
            components_by_category[category] = []
            for name in names:
                low, high = BASE_PRICE_RANGE[category]
                price = round(random.uniform(low, high), 2)
                c = Component(
                    name=name,
                    sku=f"{category[:3].upper()}-{random.randint(1000,9999)}",
                    category=category,
                    supplier=random.choice(SUPPLIERS),
                    current_price=price,
                )
                db.session.add(c)
                components_by_category[category].append(c)
        db.session.commit()
        core_categories = ["frame", "wheel", "brake", "gear", "seat", "handlebar", "pedal", "chain", "tire"]
        qty_map = {"frame": 1, "wheel": 2, "brake": 2, "gear": 1, "seat": 1,
                   "handlebar": 1, "pedal": 1, "chain": 1, "tire": 2}

        bicycles = []
        for name, category, code in BICYCLE_TEMPLATES:
            bicycle = Bicycle(
                name=name,
                model_code=code,
                category=category,
                labor_cost=round(random.uniform(400, 1200), 2),
                markup_percent=round(random.uniform(18, 35), 1),
            )
            db.session.add(bicycle)
            db.session.flush()

            for cat in core_categories:
                component = random.choice(components_by_category[cat])
                db.session.add(BicycleComponent(
                    bicycle_id=bicycle.id, component_id=component.id, quantity=qty_map[cat]
                ))
            bicycles.append(bicycle)
        db.session.commit()

        sample_components = random.sample(
            [c for cat in components_by_category.values() for c in cat], 6
        )
        for c in sample_components:
            old_price = c.current_price
            change = round(old_price * random.uniform(-0.08, 0.15), 2)
            new_price = round(old_price + change, 2)
            history = ComponentPriceHistory(
                component_id=c.id, old_price=old_price, new_price=new_price,
                reason=random.choice(["Supplier rate revision", "Raw material cost increase", "Bulk purchase discount"]),
                changed_at=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
            )
            db.session.add(history)
            c.current_price = new_price
        db.session.commit()

        customers = [("Ravi Kumar", "ravi@example.com"), ("Anita Sharma", "anita@example.com"), ("Vikram Singh", "vikram@example.com")]
        for i, (cust_name, cust_email) in enumerate(customers):
            bicycle = random.choice(bicycles)
            qty = random.choice([1, 5, 12])
            breakdown = PricingEngine.calculate_final_price(bicycle, quantity=qty)
            q = Quotation(
                quotation_number=f"CPE-{datetime.utcnow().year}-{i+1:04d}",
                bicycle_id=bicycle.id,
                customer_name=cust_name,
                customer_email=cust_email,
                quantity=qty,
                parts_cost_snapshot=breakdown["parts_cost"],
                labor_cost_snapshot=breakdown["labor_cost"],
                markup_percent_snapshot=breakdown["markup_percent"],
                discount_percent=breakdown["total_discount_percent"],
                tax_percent=breakdown["tax_percent"],
                unit_price_snapshot=breakdown["unit_price_after_discount"],
                total_price=breakdown["grand_total"],
                valid_until=datetime.utcnow() + timedelta(days=15),
            )
            db.session.add(q)
            db.session.flush()
            for bc in bicycle.components:
                db.session.add(QuotationComponentSnapshot(
                    quotation_id=q.id, component_name=bc.component.name,
                    component_category=bc.component.category,
                    unit_price_at_time=bc.component.current_price, quantity=bc.quantity,
                ))
        db.session.commit()

        print(f"Seeded {Component.query.count()} components, "
              f"{Bicycle.query.count()} bicycles, "
              f"{Quotation.query.count()} quotations.")


if __name__ == "__main__":
    seed()
