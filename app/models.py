from datetime import datetime
from flask_login import UserMixin
from app.extensions import db  # Critical: Shared instance to prevent RuntimeError

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True) 
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='staff') # 'admin' or 'staff'

    def __repr__(self):
        return f'<User {self.username}>'

class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_no = db.Column(db.String(20), unique=True, nullable=False)
    model_type = db.Column(db.String(50)) # e.g., Xylo, Tavera, Swift
    driver_name = db.Column(db.String(100))
    driver_phone = db.Column(db.String(15))
    
    # TN Compliance Fields (Crucial for Dashboard Alerts)
    fc_expiry = db.Column(db.Date, nullable=True)
    insurance_expiry = db.Column(db.Date, nullable=True)
    s_guard_fitted = db.Column(db.Boolean, default=True)
    
    # Relationship to access trips directly from a vehicle object
    # backref='vehicle' allows trip.vehicle.vehicle_no access
    trips = db.relationship('Trip', backref='vehicle', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Vehicle {self.vehicle_no}>'

class Trip(db.Model):
    __tablename__ = 'trips'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    
    # Trip & Client Info
    client_name = db.Column(db.String(100)) # e.g., Cognizant, StockX
    source = db.Column(db.String(100))
    destination = db.Column(db.String(100))
    
    # Measurements
    total_km = db.Column(db.Float, nullable=False, default=0.0)
    rate_per_km = db.Column(db.Float, nullable=False, default=0.0)
    
    # Financials (Calculated logic happens in routes.py before commit)
    gross_amount = db.Column(db.Float, default=0.0)
    diesel_deduction = db.Column(db.Float, default=0.0)
    service_charge = db.Column(db.Float, default=0.0) # The 2% Logistics Service Charge
    net_payable = db.Column(db.Float, default=0.0)
    
    # Status Management
    is_paid = db.Column(db.Boolean, default=False)
    payment_date = db.Column(db.DateTime, nullable=True)
    bill_pdf_url = db.Column(db.String(300)) # Future S3 / AWS RDS compatibility

    def __repr__(self):
        return f'<Trip {self.id} for {self.client_name}>'