# Database Models for Genesis Complex Hostel Management System

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class Admin(db.Model):
    """Administrator model for authentication."""
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        """Hash and set the password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check the password against the hash."""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<Admin {self.username}>'


class Room(db.Model):
    """Room model for hostel rooms."""
    __tablename__ = 'rooms'
    
    id = db.Column(db.Integer, primary_key=True)
    room_number = db.Column(db.String(20), unique=True, nullable=False)
    floor = db.Column(db.Integer, nullable=False, default=1)
    capacity = db.Column(db.Integer, nullable=False, default=2)
    room_type = db.Column(db.String(50), default='Standard')  # Standard, Deluxe, Suite
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with students
    students = db.relationship('Student', backref='room', lazy=True)
    
    @property
    def current_occupancy(self):
        """Get the current number of students in the room."""
        return len(self.students)
    
    @property
    def available_beds(self):
        """Get the number of available beds."""
        return self.capacity - self.current_occupancy
    
    def __repr__(self):
        return f'<Room {self.room_number}>'


class Student(db.Model):
    """Student model for hostel residents."""
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text)
    guardian_name = db.Column(db.String(100))
    guardian_phone = db.Column(db.String(20))
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=True)
    admission_date = db.Column(db.Date, default=datetime.utcnow().date)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship with fees
    fees = db.relationship('Fee', backref='student', lazy=True, cascade='all, delete-orphan')
    
    @property
    def total_dues(self):
        """Calculate total pending dues."""
        return sum(fee.amount for fee in self.fees if fee.status == 'Pending')
    
    @property
    def total_paid(self):
        """Calculate total paid amount."""
        return sum(fee.amount for fee in self.fees if fee.status == 'Paid')
    
    def __repr__(self):
        return f'<Student {self.name}>'


class Fee(db.Model):
    """Fee model for tracking payments."""
    __tablename__ = 'fees'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    fee_type = db.Column(db.String(50), nullable=False)  # Monthly, Semesterly, Security Deposit, Mess
    description = db.Column(db.Text)
    due_date = db.Column(db.Date, nullable=False)
    paid_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='Pending')  # Pending, Paid, Overdue
    payment_method = db.Column(db.String(50))  # Cash, Online, Bank Transfer
    receipt_number = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def mark_as_paid(self, payment_method='Cash', receipt_number=None):
        """Mark the fee as paid."""
        self.status = 'Paid'
        self.paid_date = datetime.utcnow().date()
        self.payment_method = payment_method
        if receipt_number:
            self.receipt_number = receipt_number
    
    def __repr__(self):
        return f'<Fee {self.fee_type} - {self.amount}>'


def init_db(app):
    """Initialize the database with default admin."""
    with app.app_context():
        db.create_all()
        
        # Create default admin if not exists
        if not Admin.query.filter_by(username='admin').first():
            admin = Admin(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print('Default admin created: admin / admin123')
