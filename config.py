import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "cycle_pricing.db")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEFAULT_TAX_PERCENT = 18.0          
    QUOTATION_VALIDITY_DAYS = 15        
    LOW_MARGIN_THRESHOLD_PERCENT = 15.0  
    
    BULK_DISCOUNT_TIERS = [
        (20, 10.0),
        (10, 6.0),
        (5, 3.0),
        (1, 0.0),
    ]
