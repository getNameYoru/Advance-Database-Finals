import os
from urllib.parse import quote_plus


class Config:
    """
    Configuration class for the Grocery Inventory System.
    Contains all application settings and database connection parameters.
    """
    
    # Secret key for session management and CSRF protection
    # Can be overridden by environment variable for production
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-2026'
    
    # SQL Server Connection String using pyodbc
    # Server: localhost\SQLEXPRESS (SQL Server Express instance)
    # Database: inventory_db
    # Authentication: Windows Authentication (Trusted_Connection=yes)
    SQL_SERVER_CONNECTION = (
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=localhost\\SQLEXPRESS;'
        'DATABASE=inventory_db;'
        'Trusted_Connection=yes;'
    )
    
    # Alternative connection string format (commented out)
    # If you need to specify a different ODBC driver version, use one of these:
    # SQL_SERVER_CONNECTION = (
    #     'DRIVER={SQL Server};'
    #     'SERVER=localhost;'
    #     'DATABASE=inventory_db;'
    #     'Trusted_Connection=yes;'
    # )
    
    # For SQL Server Authentication (username/password) instead of Windows Auth:
    # SQL_SERVER_CONNECTION = (
    #     'DRIVER={ODBC Driver 17 for SQL Server};'
    #     'SERVER=localhost;'
    #     'DATABASE=inventory_db;'
    #     'UID=your_username;'
    #     'PWD=your_password;'
    # )
    
    # Application Settings
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
    TESTING = False
    
    # Session Configuration
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour in seconds
    
    # Database Settings
    DB_TIMEOUT = 30  # Connection timeout in seconds
    DB_POOL_SIZE = 5  # Connection pool size
    
    # Pagination
    ITEMS_PER_PAGE = 20
    
    # File Upload Settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max file size
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'csv', 'xlsx'}
    
    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.path.join(os.path.dirname(__file__), 'logs', 'app.log')
    
    @staticmethod
    def init_app(app):
        """
        Initialize application with configuration.
        Can be used for additional setup tasks.
        """
        # Create necessary directories
        if not os.path.exists(Config.UPLOAD_FOLDER):
            os.makedirs(Config.UPLOAD_FOLDER)
        
        log_dir = os.path.dirname(Config.LOG_FILE)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True  # Require HTTPS
    
    # Override with environment variables in production
    SECRET_KEY = os.environ.get('SECRET_KEY') or Config.SECRET_KEY
    
    @staticmethod
    def init_app(app):
        """Initialize production app and validate required settings."""
        Config.init_app(app)
        
        # Validate that SECRET_KEY is set from environment in production
        if not os.environ.get('SECRET_KEY'):
            import warnings
            warnings.warn(
                "SECRET_KEY environment variable is not set. "
                "Using default key is insecure for production!",
                RuntimeWarning
            )


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    DEBUG = True
    # Use a test database
    SQL_SERVER_CONNECTION = (
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=localhost;'
        'DATABASE=inventory_db_test;'
        'Trusted_Connection=yes;'
    )


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
