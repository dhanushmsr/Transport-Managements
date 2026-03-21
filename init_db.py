import os
from app import create_app
from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash

# Create the app instance
app = create_app()

with app.app_context():
    # Step 1: Create all tables (Users, Vehicles, Trips) in PostgreSQL
    db.create_all()
    
    # Step 2: Create a default Admin user so the client can log in immediately
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print(">>> Database initialized: Tables created and Admin user added!")
    else:
        print(">>> Database check: Tables already exist. No changes made.")