from datetime import datetime, timedelta
from extensions import db

class Component(db.Model):
   
    __tablename__ = "components"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(40), unique=True, nullable=False)
    category = db.Column(db.String(50), nullable=False)   
    supplier = db.Column(db.String(120), nullable=False)
    current_price = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    price_history = db.relationship(
        "ComponentPriceHistory", backref="component",
        cascade="all, delete-orphan", order_by="ComponentPriceHistory.changed_at.desc()"
    )

    def update_price(self, new_price, reason="Manual update"):
       
        if new_price == self.current_price:
            return  

        history_entry = ComponentPriceHistory(
            component_id=self.id,
            old_price=self.current_price,
            new_price=new_price,
            reason=reason,
        )
        db.session.add(history_entry)
        self.current_price = new_price

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "sku": self.sku,
            "category": self.category,
            "supplier": self.supplier,
            "current_price": self.current_price,
        }


class ComponentPriceHistory(db.Model):
   
    __tablename__ = "component_price_history"

    id = db.Column(db.Integer, primary_key=True)
    component_id = db.Column(db.Integer, db.ForeignKey("components.id"), nullable=False)
    old_price = db.Column(db.Float, nullable=False)
    new_price = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(255))
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "old_price": self.old_price,
            "new_price": self.new_price,
            "reason": self.reason,
            "changed_at": self.changed_at.strftime("%Y-%m-%d %H:%M"),
        }


class Bicycle(db.Model):
   
    __tablename__ = "bicycles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    model_code = db.Column(db.String(40), unique=True, nullable=False)
    category = db.Column(db.String(50), nullable=False)  
    labor_cost = db.Column(db.Float, nullable=False, default=500.0)
    markup_percent = db.Column(db.Float, nullable=False, default=25.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    components = db.relationship(
        "BicycleComponent", backref="bicycle", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "model_code": self.model_code,
            "category": self.category,
            "labor_cost": self.labor_cost,
            "markup_percent": self.markup_percent,
            "is_active": self.is_active,
        }


class BicycleComponent(db.Model):
  
    __tablename__ = "bicycle_components"

    id = db.Column(db.Integer, primary_key=True)
    bicycle_id = db.Column(db.Integer, db.ForeignKey("bicycles.id"), nullable=False)
    component_id = db.Column(db.Integer, db.ForeignKey("components.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    component = db.relationship("Component")


class Quotation(db.Model):
   
    __tablename__ = "quotations"

    id = db.Column(db.Integer, primary_key=True)
    quotation_number = db.Column(db.String(30), unique=True, nullable=False)
    bicycle_id = db.Column(db.Integer, db.ForeignKey("bicycles.id"), nullable=False)

    customer_name = db.Column(db.String(120), nullable=False)
    customer_email = db.Column(db.String(120))
    quantity = db.Column(db.Integer, nullable=False, default=1)

    
    parts_cost_snapshot = db.Column(db.Float, nullable=False)
    labor_cost_snapshot = db.Column(db.Float, nullable=False)
    markup_percent_snapshot = db.Column(db.Float, nullable=False)
    discount_percent = db.Column(db.Float, nullable=False, default=0.0)
    tax_percent = db.Column(db.Float, nullable=False, default=18.0)
    unit_price_snapshot = db.Column(db.Float, nullable=False)   
    total_price = db.Column(db.Float, nullable=False)          

    status = db.Column(db.String(20), nullable=False, default="Pending") 
    valid_until = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bicycle = db.relationship("Bicycle")
    line_items = db.relationship(
        "QuotationComponentSnapshot", backref="quotation", cascade="all, delete-orphan"
    )

    def is_expired(self):
        return datetime.utcnow() > self.valid_until

    def refresh_status(self):
        
        if self.status == "Pending" and self.is_expired():
            self.status = "Expired"


class QuotationComponentSnapshot(db.Model):
   
    __tablename__ = "quotation_component_snapshots"

    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id"), nullable=False)
    component_name = db.Column(db.String(120), nullable=False)
    component_category = db.Column(db.String(50), nullable=False)
    unit_price_at_time = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    @property
    def line_total(self):
        return round(self.unit_price_at_time * self.quantity, 2)
