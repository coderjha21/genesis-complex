# Configuration settings for Genesis Complex Hostel Management System

import os

class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'genesis-complex-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///hostel.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
