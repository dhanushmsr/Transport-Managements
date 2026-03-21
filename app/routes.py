from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app.models import User, Vehicle, Trip
from app.extensions import db  # Shared instance
from datetime import datetime, timedelta
from sqlalchemy import func

# Define the single main blueprint
main_bp = Blueprint('main', __name__)

# ==========================================
# 1. AUTHENTICATION & USER MANAGEMENT
# ==========================================
@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Welcome back to the Logistics Portal!', 'success')
            return redirect(url_for('main.dashboard'))
        else:
            flash('Invalid username or password', 'danger')
            
    return render_template('login.html')

@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Successfully logged out.', 'info')
    return redirect(url_for('main.login'))

@main_bp.route('/register-staff', methods=['GET', 'POST'])
@login_required
def register_staff():
    if current_user.role != 'admin':
        flash('Unauthorized access! Only admins can register staff.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'warning')
        else:
            new_user = User(
                username=username,
                password_hash=generate_password_hash(password),
                role='staff'
            )
            db.session.add(new_user)
            db.session.commit()
            flash(f'Staff account for {username} created successfully!', 'success')
            return redirect(url_for('main.dashboard'))
            
    return render_template('register_staff.html')

@main_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_pw = request.form.get('old_password')
        new_pw = request.form.get('new_password')
        confirm_pw = request.form.get('confirm_password')

        if not check_password_hash(current_user.password_hash, old_pw):
            flash('Current password incorrect', 'danger')
        elif new_pw != confirm_pw:
            flash('New passwords do not match', 'danger')
        else:
            current_user.password_hash = generate_password_hash(new_pw)
            db.session.commit()
            flash('Password updated successfully!', 'success')
            return redirect(url_for('main.dashboard'))
    return render_template('change_password.html')

# ==========================================
# 2. SELF-SERVICE PASSWORD RESET
# ==========================================
@main_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        # This is the "Auth" part: checking a secret key instead of email
        security_key = request.form.get('security_answer', '').lower().strip()
        new_pw = request.form.get('new_password')
        confirm_pw = request.form.get('confirm_password')

        user = User.query.filter_by(username=username).first()

        if not user:
            flash("Username not found.", "danger")
        elif security_key != "kumaraguru":  # Fixed Security Key
            flash("Incorrect Security Key. Access Denied.", "danger")
        elif new_pw != confirm_pw:
            flash("New passwords do not match.", "warning")
        else:
            user.password_hash = generate_password_hash(new_pw)
            db.session.commit()
            flash(f"Password for {username} reset successfully! Please login.", "success")
            return redirect(url_for('main.login'))
            
    return render_template('forgot_password.html')

# ==========================================
# 3. DASHBOARD & ALERTS
# ==========================================
@main_bp.route('/')
@main_bp.route('/dashboard')
@login_required
def dashboard():
    today = datetime.now().date()
    alert_limit = today + timedelta(days=15)
    
    fc_alerts = Vehicle.query.filter(Vehicle.fc_expiry <= alert_limit).all()
    ins_alerts = Vehicle.query.filter(Vehicle.insurance_expiry <= alert_limit).all()
    
    rev_query = db.session.query(func.sum(Trip.gross_amount)).scalar() or 0
    pend_query = db.session.query(func.sum(Trip.net_payable)).filter_by(is_paid=False).scalar() or 0
    
    stats = {
        "revenue": rev_query,
        "pending": pend_query,
        "received": rev_query - pend_query,
        "total_vehicles": Vehicle.query.count()
    }

    recent_trips = Trip.query.order_by(Trip.date.desc()).limit(5).all()

    return render_template('dashboard.html', 
                           stats=stats, 
                           fc_alerts=fc_alerts, 
                           insurance_alerts=ins_alerts, 
                           recent_trips=recent_trips,
                           today=today)

# ==========================================
# 4. BILLING & AUTO-FILL
# ==========================================
@main_bp.route('/get_vehicle_details/<v_no>')
@login_required
def get_vehicle_details(v_no):
    v = Vehicle.query.filter_by(vehicle_no=v_no).first()
    if v:
        return jsonify({'success': True, 'model': v.model_type, 'driver': v.driver_name})
    return jsonify({'success': False})

@main_bp.route('/add-trip', methods=['GET', 'POST'])
@login_required
def add_trip():
    if request.method == 'POST':
        vehicle_no = request.form.get('vehicle_no')
        v = Vehicle.query.filter_by(vehicle_no=vehicle_no).first()
        
        if not v:
            flash(f'Vehicle {vehicle_no} not found in master!', 'danger')
            return redirect(url_for('main.add_trip'))

        try:
            km = float(request.form.get('total_km') or 0)
            rate = float(request.form.get('rate_per_km') or 0)
            diesel = float(request.form.get('diesel_deduction') or 0)
            
            gross = km * rate
            service_charge = gross * 0.02 
            net = gross - service_charge - diesel
            
            new_trip = Trip(
                vehicle_id=v.id, 
                client_name=request.form.get('client_name'),
                total_km=km, 
                rate_per_km=rate, 
                gross_amount=gross,
                service_charge=service_charge, 
                diesel_deduction=diesel,
                net_payable=net, 
                is_paid=False
            )
            db.session.add(new_trip)
            db.session.commit()
            flash('Trip recorded and bill generated!', 'success')
            return redirect(url_for('main.view_bills'))
        except ValueError:
            flash('Invalid numeric values.', 'danger')
            return redirect(url_for('main.add_trip'))
        
    return render_template('add_trip.html')

@main_bp.route('/view-bills')
@login_required
def view_bills():
    status = request.args.get('status')
    if status == 'paid':
        trips = Trip.query.filter_by(is_paid=True).order_by(Trip.date.desc()).all()
    elif status == 'unpaid':
        trips = Trip.query.filter_by(is_paid=False).order_by(Trip.date.desc()).all()
    else:
        trips = Trip.query.order_by(Trip.date.desc()).all()
    return render_template('view_bills.html', trips=trips, status=status)

@main_bp.route('/clear-payment/<int:trip_id>', methods=['POST'])
@login_required
def clear_payment(trip_id):
    trip = Trip.query.get_or_404(trip_id)
    trip.is_paid = True
    trip.payment_date = datetime.now()
    db.session.commit()
    flash(f'Payment for Trip #{trip_id} cleared.', 'success')
    return redirect(url_for('main.view_bills', status='unpaid'))

@main_bp.route('/print-bill/<int:trip_id>')
@login_required
def print_bill(trip_id):
    trip = Trip.query.get_or_404(trip_id)
    return render_template('billing/print_invoice.html', trip=trip)

# ==========================================
# 5. INVENTORY / FLEET MASTER
# ==========================================
@main_bp.route('/vehicles')
@login_required
def list_vehicles():
    vehicles = Vehicle.query.all()
    return render_template('inventory/list.html', vehicles=vehicles, today=datetime.now().date())

@main_bp.route('/vehicles/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    if request.method == 'POST':
        try:
            fc_date = datetime.strptime(request.form.get('fc_expiry'), '%Y-%m-%d').date()
            ins_date = datetime.strptime(request.form.get('insurance_expiry'), '%Y-%m-%d').date()
            
            new_v = Vehicle(
                vehicle_no=request.form.get('vehicle_no').upper(),
                model_type=request.form.get('model_type'),
                driver_name=request.form.get('driver_name'),
                driver_phone=request.form.get('driver_phone'),
                fc_expiry=fc_date,
                insurance_expiry=ins_date,
                s_guard_fitted='s_guard' in request.form
            )
            db.session.add(new_v)
            db.session.commit()
            flash('Vehicle registered!', 'success')
            return redirect(url_for('main.list_vehicles'))
        except Exception:
            flash('Error adding vehicle.', 'danger')
            
    return render_template('inventory/add_edit.html', vehicle=None)

@main_bp.route('/vehicles/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_vehicle(id):
    vehicle = Vehicle.query.get_or_404(id)
    if request.method == 'POST':
        try:
            vehicle.driver_name = request.form.get('driver_name')
            vehicle.driver_phone = request.form.get('driver_phone')
            vehicle.fc_expiry = datetime.strptime(request.form.get('fc_expiry'), '%Y-%m-%d').date()
            vehicle.insurance_expiry = datetime.strptime(request.form.get('insurance_expiry'), '%Y-%m-%d').date()
            vehicle.s_guard_fitted = 's_guard' in request.form
            
            db.session.commit()
            flash('Vehicle details updated!', 'success')
            return redirect(url_for('main.list_vehicles'))
        except Exception:
            flash('Error updating vehicle.', 'danger')
            
    return render_template('inventory/add_edit.html', vehicle=vehicle)