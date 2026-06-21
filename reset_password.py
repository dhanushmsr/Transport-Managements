from werkzeug.security import generate_password_hash
from app import create_app
from app.extensions import db
from app.models import User

app = create_app('dev')

with app.app_context():
    user = User.query.filter_by(username='admin').first()

    if user:
        user.password_hash = generate_password_hash('newpassword123')
        db.session.commit()
        print("Password reset successful")
    else:
        print("Admin user not found")