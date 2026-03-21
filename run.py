import os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

# Import the factory and the shared extensions
from app import create_app
from app.extensions import db
from app.models import User, Vehicle

# Initialize the Flask application
app = create_app('dev')

def seed_database():
    """Initializes the database with an admin user and sample data."""
    with app.app_context():
        # Ensure the instance folder exists for SQLite
        if not os.path.exists(app.instance_path):
            os.makedirs(app.instance_path)

        # Creates the transport.db file and all tables if they don't exist
        print(">>> Checking/Creating database tables...")
        db.create_all()
        
        # 1. Create Default Admin if the User table is empty
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@transport.com',
                password_hash=generate_password_hash('admin123'),
                role='admin'
            )
            db.session.add(admin)
            print(">>> Success: Admin User Created (User: admin / Pass: admin123)")
        else:
            print(">>> Admin user already exists.")

        # 2. Create a Sample Vehicle for TN Compliance & Auto-fill Testing
        if not Vehicle.query.first():
            # Setting FC Expiry to 10 days from now to trigger the Dashboard Alert
            sample_v = Vehicle(
                vehicle_no='TN-01-AB-1234',
                model_type='Xylo',
                driver_name='Muthu',
                driver_phone='9876543210',
                fc_expiry=datetime.now().date() + timedelta(days=10),
                insurance_expiry=datetime.now().date() + timedelta(days=100),
                s_guard_fitted=True
            )
            db.session.add(sample_v)
            print(">>> Success: Sample Vehicle Created (TN-01-AB-1234)")
        else:
            print(">>> Fleet master already contains data.")

        db.session.commit()
        print(">>> Database seeding complete.")

if __name__ == '__main__':
    # Initialize DB and Seed data before starting the server
    seed_database()
    
    # Start the server
    # host='0.0.0.0' allows access from other devices on the same network
    print("\nStarting TN Transport Management System on http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)