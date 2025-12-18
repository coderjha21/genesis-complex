# Genesis Complex Hostel Management System - Main Application

from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime, date
from config import Config
from models import db, init_db, Admin, Student, Room, Fee
from auth import auth_bp, login_required

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)

# Register blueprints
app.register_blueprint(auth_bp)

# Context processor to inject variables into all templates
@app.context_processor
def inject_globals():
    return {'today': date.today()}

# Initialize database tables and default admin
with app.app_context():
    init_db(app)


# ==================== Dashboard ====================

@app.route('/')
@login_required
def dashboard():
    """Main dashboard with statistics."""
    total_students = Student.query.filter_by(is_active=True).count()
    total_rooms = Room.query.count()
    occupied_rooms = Room.query.join(Student).filter(Student.is_active == True).distinct().count()
    
    # Calculate pending dues
    pending_fees = Fee.query.filter_by(status='Pending').all()
    total_pending_dues = sum(fee.amount for fee in pending_fees)
    
    # Recent students
    recent_students = Student.query.filter_by(is_active=True).order_by(Student.created_at.desc()).limit(5).all()
    
    # Overdue fees
    overdue_fees = Fee.query.filter(
        Fee.status == 'Pending',
        Fee.due_date < date.today()
    ).all()
    
    return render_template('dashboard.html',
                           total_students=total_students,
                           total_rooms=total_rooms,
                           occupied_rooms=occupied_rooms,
                           total_pending_dues=total_pending_dues,
                           recent_students=recent_students,
                           overdue_fees=overdue_fees)


# ==================== Student Management ====================

@app.route('/students')
@login_required
def student_list():
    """List all students."""
    search = request.args.get('search', '')
    status_filter = request.args.get('status', 'active')
    
    query = Student.query
    
    if status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)
    
    if search:
        query = query.filter(
            (Student.name.ilike(f'%{search}%')) |
            (Student.email.ilike(f'%{search}%')) |
            (Student.phone.ilike(f'%{search}%'))
        )
    
    students = query.order_by(Student.name).all()
    return render_template('students/list.html', students=students, search=search, status_filter=status_filter)


@app.route('/students/add', methods=['GET', 'POST'])
@login_required
def student_add():
    """Add a new student."""
    rooms = Room.query.filter_by(is_available=True).all()
    available_rooms = [room for room in rooms if room.available_beds > 0]
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        guardian_name = request.form.get('guardian_name', '').strip()
        guardian_phone = request.form.get('guardian_phone', '').strip()
        room_id = request.form.get('room_id')
        admission_date_str = request.form.get('admission_date')
        
        # Validation
        if not name or not email or not phone:
            flash('Name, Email, and Phone are required.', 'danger')
            return render_template('students/form.html', rooms=available_rooms, student=None)
        
        # Check for duplicate email
        if Student.query.filter_by(email=email).first():
            flash('A student with this email already exists.', 'danger')
            return render_template('students/form.html', rooms=available_rooms, student=None)
        
        # Parse admission date
        admission_date = None
        if admission_date_str:
            try:
                admission_date = datetime.strptime(admission_date_str, '%Y-%m-%d').date()
            except ValueError:
                admission_date = date.today()
        else:
            admission_date = date.today()
        
        # Create student
        student = Student(
            name=name,
            email=email,
            phone=phone,
            address=address,
            guardian_name=guardian_name,
            guardian_phone=guardian_phone,
            room_id=int(room_id) if room_id else None,
            admission_date=admission_date
        )
        
        db.session.add(student)
        db.session.commit()
        
        flash(f'Student "{name}" has been added successfully.', 'success')
        return redirect(url_for('student_list'))
    
    return render_template('students/form.html', rooms=available_rooms, student=None)


@app.route('/students/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def student_edit(id):
    """Edit an existing student."""
    student = Student.query.get_or_404(id)
    rooms = Room.query.filter_by(is_available=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        guardian_name = request.form.get('guardian_name', '').strip()
        guardian_phone = request.form.get('guardian_phone', '').strip()
        room_id = request.form.get('room_id')
        is_active = request.form.get('is_active') == 'on'
        
        # Validation
        if not name or not email or not phone:
            flash('Name, Email, and Phone are required.', 'danger')
            return render_template('students/form.html', rooms=rooms, student=student)
        
        # Check for duplicate email (excluding current student)
        existing = Student.query.filter(Student.email == email, Student.id != id).first()
        if existing:
            flash('A student with this email already exists.', 'danger')
            return render_template('students/form.html', rooms=rooms, student=student)
        
        # Update student
        student.name = name
        student.email = email
        student.phone = phone
        student.address = address
        student.guardian_name = guardian_name
        student.guardian_phone = guardian_phone
        student.room_id = int(room_id) if room_id else None
        student.is_active = is_active
        
        db.session.commit()
        
        flash(f'Student "{name}" has been updated successfully.', 'success')
        return redirect(url_for('student_list'))
    
    return render_template('students/form.html', rooms=rooms, student=student)


@app.route('/students/<int:id>/delete', methods=['POST'])
@login_required
def student_delete(id):
    """Delete a student."""
    student = Student.query.get_or_404(id)
    name = student.name
    
    db.session.delete(student)
    db.session.commit()
    
    flash(f'Student "{name}" has been deleted.', 'success')
    return redirect(url_for('student_list'))


@app.route('/students/<int:id>')
@login_required
def student_detail(id):
    """View student details."""
    student = Student.query.get_or_404(id)
    fees = Fee.query.filter_by(student_id=id).order_by(Fee.due_date.desc()).all()
    return render_template('students/detail.html', student=student, fees=fees)


# ==================== Room Management ====================

@app.route('/rooms')
@login_required
def room_list():
    """List all rooms."""
    rooms = Room.query.order_by(Room.floor, Room.room_number).all()
    return render_template('rooms/list.html', rooms=rooms)


@app.route('/rooms/add', methods=['GET', 'POST'])
@login_required
def room_add():
    """Add a new room."""
    if request.method == 'POST':
        room_number = request.form.get('room_number', '').strip()
        floor = request.form.get('floor', '1')
        capacity = request.form.get('capacity', '2')
        room_type = request.form.get('room_type', 'Standard')
        
        # Validation
        if not room_number:
            flash('Room number is required.', 'danger')
            return render_template('rooms/form.html', room=None)
        
        # Check for duplicate room number
        if Room.query.filter_by(room_number=room_number).first():
            flash('A room with this number already exists.', 'danger')
            return render_template('rooms/form.html', room=None)
        
        # Create room
        room = Room(
            room_number=room_number,
            floor=int(floor),
            capacity=int(capacity),
            room_type=room_type
        )
        
        db.session.add(room)
        db.session.commit()
        
        flash(f'Room "{room_number}" has been added successfully.', 'success')
        return redirect(url_for('room_list'))
    
    return render_template('rooms/form.html', room=None)


@app.route('/rooms/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def room_edit(id):
    """Edit an existing room."""
    room = Room.query.get_or_404(id)
    
    if request.method == 'POST':
        room_number = request.form.get('room_number', '').strip()
        floor = request.form.get('floor', '1')
        capacity = request.form.get('capacity', '2')
        room_type = request.form.get('room_type', 'Standard')
        is_available = request.form.get('is_available') == 'on'
        
        # Validation
        if not room_number:
            flash('Room number is required.', 'danger')
            return render_template('rooms/form.html', room=room)
        
        # Check for duplicate room number (excluding current room)
        existing = Room.query.filter(Room.room_number == room_number, Room.id != id).first()
        if existing:
            flash('A room with this number already exists.', 'danger')
            return render_template('rooms/form.html', room=room)
        
        # Update room
        room.room_number = room_number
        room.floor = int(floor)
        room.capacity = int(capacity)
        room.room_type = room_type
        room.is_available = is_available
        
        db.session.commit()
        
        flash(f'Room "{room_number}" has been updated successfully.', 'success')
        return redirect(url_for('room_list'))
    
    return render_template('rooms/form.html', room=room)


@app.route('/rooms/<int:id>/delete', methods=['POST'])
@login_required
def room_delete(id):
    """Delete a room."""
    room = Room.query.get_or_404(id)
    
    # Check if room has students
    if room.students:
        flash('Cannot delete room with assigned students. Please reassign students first.', 'danger')
        return redirect(url_for('room_list'))
    
    room_number = room.room_number
    db.session.delete(room)
    db.session.commit()
    
    flash(f'Room "{room_number}" has been deleted.', 'success')
    return redirect(url_for('room_list'))


# ==================== Fee Management ====================

@app.route('/fees')
@login_required
def fee_list():
    """List all fees."""
    status_filter = request.args.get('status', 'all')
    student_id = request.args.get('student_id')
    
    query = Fee.query
    
    if status_filter == 'pending':
        query = query.filter_by(status='Pending')
    elif status_filter == 'paid':
        query = query.filter_by(status='Paid')
    elif status_filter == 'overdue':
        query = query.filter(Fee.status == 'Pending', Fee.due_date < date.today())
    
    if student_id:
        query = query.filter_by(student_id=int(student_id))
    
    fees = query.order_by(Fee.due_date.desc()).all()
    students = Student.query.filter_by(is_active=True).order_by(Student.name).all()
    
    return render_template('fees/list.html', fees=fees, students=students, 
                           status_filter=status_filter, selected_student_id=student_id)


@app.route('/fees/add', methods=['GET', 'POST'])
@login_required
def fee_add():
    """Add a new fee record."""
    students = Student.query.filter_by(is_active=True).order_by(Student.name).all()
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        amount = request.form.get('amount', '0')
        fee_type = request.form.get('fee_type', 'Monthly')
        description = request.form.get('description', '').strip()
        due_date_str = request.form.get('due_date')
        
        # Validation
        if not student_id or not amount or not due_date_str:
            flash('Student, Amount, and Due Date are required.', 'danger')
            return render_template('fees/form.html', students=students, fee=None)
        
        # Parse due date
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid due date format.', 'danger')
            return render_template('fees/form.html', students=students, fee=None)
        
        # Create fee
        fee = Fee(
            student_id=int(student_id),
            amount=float(amount),
            fee_type=fee_type,
            description=description,
            due_date=due_date
        )
        
        db.session.add(fee)
        db.session.commit()
        
        flash('Fee record has been added successfully.', 'success')
        return redirect(url_for('fee_list'))
    
    return render_template('fees/form.html', students=students, fee=None)


@app.route('/fees/<int:id>/pay', methods=['POST'])
@login_required
def fee_pay(id):
    """Mark a fee as paid."""
    fee = Fee.query.get_or_404(id)
    payment_method = request.form.get('payment_method', 'Cash')
    receipt_number = request.form.get('receipt_number', '').strip()
    
    fee.mark_as_paid(payment_method, receipt_number if receipt_number else None)
    db.session.commit()
    
    flash(f'Fee marked as paid. Receipt: {receipt_number or "N/A"}', 'success')
    return redirect(url_for('fee_list'))


@app.route('/fees/<int:id>/delete', methods=['POST'])
@login_required
def fee_delete(id):
    """Delete a fee record."""
    fee = Fee.query.get_or_404(id)
    
    db.session.delete(fee)
    db.session.commit()
    
    flash('Fee record has been deleted.', 'success')
    return redirect(url_for('fee_list'))


# ==================== Monthly Payment Report ====================

@app.route('/monthly-report')
@login_required
def monthly_report():
    """Monthly payment tracking report."""
    from calendar import month_name
    
    # Get selected month and year from query params
    selected_year = request.args.get('year', date.today().year, type=int)
    selected_month = request.args.get('month', date.today().month, type=int)
    
    # Get all active students
    students = Student.query.filter_by(is_active=True).order_by(Student.name).all()
    
    # Build report data
    report_data = []
    total_expected = 0
    total_paid = 0
    total_pending = 0
    
    for student in students:
        # Find fee for this month
        fee = Fee.query.filter(
            Fee.student_id == student.id,
            db.extract('year', Fee.due_date) == selected_year,
            db.extract('month', Fee.due_date) == selected_month
        ).first()
        
        if fee:
            total_expected += fee.amount
            if fee.status == 'Paid':
                total_paid += fee.amount
                status = 'paid'
            else:
                total_pending += fee.amount
                if fee.due_date < date.today():
                    status = 'overdue'
                else:
                    status = 'pending'
        else:
            status = 'no_record'
            fee = None
        
        report_data.append({
            'student': student,
            'fee': fee,
            'status': status
        })
    
    # Get available years for dropdown (from fees or current year)
    years_query = db.session.query(db.extract('year', Fee.due_date).distinct()).all()
    available_years = sorted(set([int(y[0]) for y in years_query if y[0]] + [date.today().year]), reverse=True)
    
    # Month names for dropdown
    months = [(i, month_name[i]) for i in range(1, 13)]
    
    return render_template('fees/monthly_report.html',
                           report_data=report_data,
                           selected_year=selected_year,
                           selected_month=selected_month,
                           selected_month_name=month_name[selected_month],
                           available_years=available_years,
                           months=months,
                           total_expected=total_expected,
                           total_paid=total_paid,
                           total_pending=total_pending,
                           students=students)


# ==================== Error Handlers ====================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


# ==================== Run Application ====================

if __name__ == '__main__':
    print("\n" + "="*50)
    print("Genesis Complex Hostel Management System")
    print("="*50)
    print("Local:   http://127.0.0.1:5000")
    print("Network: http://<your-ip>:5000")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
