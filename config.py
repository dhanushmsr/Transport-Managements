import os

class Config:
    """Base configuration with default settings."""
    # 1. Secret Key for session encryption (Used by Flask-Login)
    # In AWS, set this as an Environment Variable for security
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'tn-transport-secure-12345'
    
    # 2. Database Configuration
    # Automatically switches to AWS RDS if DATABASE_URL is found
    # Otherwise, it defaults to a local SQLite database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    if SQLALCHEMY_DATABASE_URI and SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        # Fix for SQLAlchemy 1.4+ which requires "postgresql://" instead of "postgres://"
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace("postgres://", "postgresql://", 1)
    
    if not SQLALCHEMY_DATABASE_URI:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///transport.db'

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 3. AWS S3 Settings (For storing PDF Invoices and documents)
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
    AWS_S3_BUCKET = os.environ.get('AWS_S3_BUCKET') or 'tn-transport-reports'

class DevelopmentConfig(Config):
    """Local development settings."""
    DEBUG = True

class ProductionConfig(Config):
    """AWS Production settings."""
    DEBUG = False
    # Enforce secure cookies in production
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

# Dictionary to select the environment
config_dict = {
    'dev': DevelopmentConfig,
    'prod': ProductionConfig,
    'production': ProductionConfig
}