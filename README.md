# Cycle Pricing Engine

A Flask + SQLite project that manages bicycle configurations built from
individually-priced components, and computes dynamic, transparent
pricing instead of storing a single fixed "price" field.

## The business problem

A bicycle seller doesn't sell one fixed-price product. They assemble
bicycles from parts (frame, wheels, brakes, gears, seat...) bought from
suppliers whose prices move constantly. A plain CRUD app (just tables
with add/edit/delete) can't answer:

- "What does this bicycle actually cost to build **right now**?"
- "What did we quote this customer, and does it still hold after prices moved?"
- "Which bicycles have quietly become unprofitable after a supplier price hike?"

This project answers all three.

## Setup

```bash
pip install -r requirements.txt --break-system-packages   # or use a venv
python seed.py      # creates cycle_pricing.db with demo data
python app.py        # starts the dev server at http://127.0.0.1:5000
```

## Architecture

```
config.py            App + business-rule constants (tax %, discount tiers, thresholds)
extensions.py         Shared SQLAlchemy `db` object (avoids circular imports)
models.py             Database schema (see "Why this schema" below)
pricing_engine.py     ALL pricing math lives here — routes never calculate prices
seed.py                Demo data generator
app.py                 Flask app factory, registers blueprints
routes/
  dashboard.py          Business-intelligence aggregates
  components.py          Component CRUD + price history + search/filter
  bicycles.py             Bicycle configuration CRUD + component attach/detach + search/filter
  quotations.py            Quotation generation with frozen price snapshots
templates/               Jinja2 + Bootstrap 5 UI
```

## Why this schema (not just CRUD tables)

- **Component** stores only the *current* price. Every change goes through
  `Component.update_price()`, which auto-writes a `ComponentPriceHistory`
  row. This guarantees the audit trail can never be silently skipped.
- **Bicycle** is a *configuration*, not a priced product. It has no price
  column at all — price is always computed live from its components.
- **BicycleComponent** is a many-to-many association *object* (not a bare
  association table) because it needs to carry `quantity` (a bike needs
  2 wheels, 1 frame).
- **Quotation** freezes price numbers (`unit_price_snapshot`, `total_price`,
  etc.) at the moment it's generated, plus a `valid_until` date. This
  matches how real sales quotes behave: prices don't silently change
  underneath an already-issued quote.
- **QuotationComponentSnapshot** freezes the exact per-component prices
  used in that quote, so the breakdown a customer sees stays accurate
  even if a component is later repriced or deleted.

## The pricing formula (`pricing_engine.py`)

```
parts_cost   = Σ (component.current_price × quantity_in_bicycle)
base_cost    = parts_cost + labor_cost
unit_price   = base_cost + (base_cost × markup_percent / 100)
discount     = bulk_discount_tier(order_quantity) + manual_discount
final_unit   = unit_price − (unit_price × discount / 100)
order_total  = final_unit × order_quantity
grand_total  = order_total + (order_total × tax_percent / 100)
```

Bulk discount tiers (`config.py`, tunable):
| Quantity | Discount |
|---|---|
| 1–4   | 0% |
| 5–9   | 3% |
| 10–19 | 6% |
| 20+   | 10% |

## Feature map

| Feature | Where |
|---|---|
| Dynamic pricing engine | `pricing_engine.py` |
| Component-wise pricing | `PricingEngine.calculate_parts_cost` / `get_component_breakdown` |
| Price history | `Component.update_price()` + `/components/<id>/history` |
| Bicycle configuration management | `routes/bicycles.py`, attach/detach components with quantities |
| Quotation generation | `routes/quotations.py`, frozen snapshots, auto-expiry |
| Dashboard | `routes/dashboard.py` — pipeline value, low-margin alerts, top cost drivers, recent price changes |
| Search & filtering | Query-param filters on Components (name/SKU/category/supplier/price) and Bicycles (name/category/**live computed price range**) |

## Known simplification (stated honestly, not hidden)

Bicycle price filtering computes every bicycle's price in Python and
filters in-memory, because price isn't a stored column — it's derived.
Fine at a few thousand rows. At real "thousands of configurations ×
frequent repricing" scale, you'd add a cached/denormalized price
column that gets recalculated on component price change events,
rather than recomputing on every list request. Not implemented here
because it adds a cache-invalidation subsystem that's out of scope for
what this project is meant to demonstrate.
