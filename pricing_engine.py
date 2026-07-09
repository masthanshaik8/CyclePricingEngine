from config import Config

class PricingEngine:

    @staticmethod
    def calculate_parts_cost(bicycle):
        total = 0.0
        for bc in bicycle.components:
            total += bc.component.current_price * bc.quantity
        return round(total, 2)

    @staticmethod
    def calculate_base_cost(bicycle):
        return round(PricingEngine.calculate_parts_cost(bicycle) + bicycle.labor_cost, 2)

    @staticmethod
    def apply_markup(base_cost, markup_percent):
        return round(base_cost + (base_cost * markup_percent / 100.0), 2)

    @staticmethod
    def get_bulk_discount_percent(quantity):
        for min_qty, discount in Config.BULK_DISCOUNT_TIERS:
            if quantity >= min_qty:
                return discount
        return 0.0

    @staticmethod
    def calculate_final_price(bicycle, quantity=1, manual_discount_percent=0.0,
                               tax_percent=None):
       
        if tax_percent is None:
            tax_percent = Config.DEFAULT_TAX_PERCENT

        parts_cost = PricingEngine.calculate_parts_cost(bicycle)
        base_cost = round(parts_cost + bicycle.labor_cost, 2)
        marked_up_unit_price = PricingEngine.apply_markup(base_cost, bicycle.markup_percent)

        bulk_discount_percent = PricingEngine.get_bulk_discount_percent(quantity)
        total_discount_percent = bulk_discount_percent + manual_discount_percent

        discount_amount_per_unit = round(marked_up_unit_price * total_discount_percent / 100.0, 2)
        unit_price_after_discount = round(marked_up_unit_price - discount_amount_per_unit, 2)

        order_subtotal = round(unit_price_after_discount * quantity, 2)
        tax_amount = round(order_subtotal * tax_percent / 100.0, 2)
        grand_total = round(order_subtotal + tax_amount, 2)

        margin_amount = round(unit_price_after_discount - base_cost, 2)
        margin_percent = round((margin_amount / base_cost) * 100, 2) if base_cost > 0 else 0.0

        return {
            "parts_cost": parts_cost,
            "labor_cost": bicycle.labor_cost,
            "base_cost": base_cost,
            "markup_percent": bicycle.markup_percent,
            "unit_price_before_discount": marked_up_unit_price,
            "bulk_discount_percent": bulk_discount_percent,
            "manual_discount_percent": manual_discount_percent,
            "total_discount_percent": total_discount_percent,
            "unit_price_after_discount": unit_price_after_discount,
            "quantity": quantity,
            "order_subtotal": order_subtotal,
            "tax_percent": tax_percent,
            "tax_amount": tax_amount,
            "grand_total": grand_total,
            "margin_amount_per_unit": margin_amount,
            "margin_percent": margin_percent,
        }

    @staticmethod
    def get_component_breakdown(bicycle):
        rows = []
        for bc in bicycle.components:
            rows.append({
                "name": bc.component.name,
                "category": bc.component.category,
                "unit_price": bc.component.current_price,
                "quantity": bc.quantity,
                "line_total": round(bc.component.current_price * bc.quantity, 2),
            })
        return sorted(rows, key=lambda r: r["line_total"], reverse=True)

    @staticmethod
    def is_low_margin(bicycle): 
        breakdown = PricingEngine.calculate_final_price(bicycle, quantity=1)
        return breakdown["margin_percent"] < Config.LOW_MARGIN_THRESHOLD_PERCENT
