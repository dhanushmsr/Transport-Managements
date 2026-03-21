from app import create_app
from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Creates the 'users', 'vehicles', and 'trips' tables
    db.create_all()
    
    # Create the default login if it doesn't exist
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("Tables created and Admin user added!")
    else:
        print("Tables already exist.")