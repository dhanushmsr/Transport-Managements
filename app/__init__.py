import os
from datetime import datetime, timezone
from flask import Flask
# Import shared instances from extensions.py
from app.extensions import db, login_manager 

def create_app(config_key=None):
    # Explicitly setting folders for local and AWS deployment reliability
    app = Flask(__name__, 
                template_folder='templates', 
                static_folder='static')

    # --- CONFIGURATION ---
    from config import config_dict
    
    # Priority: 1. Argument from run.py, 2. Env Var, 3. Default 'dev'
    if not config_key:
        config_key = os.environ.get('FLASK_ENV', 'dev')
    
    app.config.from_object(config_dict[config_key])

    # --- INITIALIZE EXTENSIONS ---
    db.init_app(app)
    login_manager.init_app(app)
    
    # Security Configuration
    # 'main.login' points to the login function inside the 'main' blueprint
    login_manager.login_view = 'main.login' 
    login_manager.login_message_category = 'info'

    # --- REGISTER BLUEPRINTS ---
    with app.app_context():
        # This will now look specifically for the file app/routes.py
        from app.routes import main_bp
        app.register_blueprint(main_bp)

    # --- CONTEXT PROCESSORS ---
    @app.context_processor
    def inject_now():
        return {
            'now': datetime.now(timezone.utc),
            'today': datetime.now().date(),
            'today_str': datetime.now().strftime('%Y-%m-%d')
        }

    # --- USER LOADER ---
    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        # Using session.get() for SQLAlchemy 2.0 stability
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    return app