from flask_login import current_user, login_required, logout_user
from flask import render_template,flash,url_for,redirect,request,jsonify
from shop import app, db
from werkzeug.security import generate_password_hash
from shop.seller.models import Seller
from shop.customers.models import CustomerRegister
from .models import AdminRegistrationForm


@app.route('/admin_logout')
@login_required
def admin_logout():
    if current_user.is_authenticated and current_user.is_admin:
        logout_user()  # Logout the current admin user
        flash('Logged out successfully!', 'success')
    return redirect(url_for('landingpage'))  # Redirect to the home page or any other desired page after logout




@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    if current_user.is_authenticated and current_user.is_admin:
        sellers = Seller.query.all()  # Fetch all sellers
        return render_template('admin/admin_dashboard.html', sellers=sellers)
    else:
        flash('You are not authorized to access this page.', 'error')
        return redirect(url_for('landingpage'))

@app.route('/admin/ban_seller/<int:seller_id>', methods=['POST'])
@login_required
def ban_seller(seller_id):
    if current_user.is_admin:
        seller = Seller.query.get_or_404(seller_id)
        seller.is_banned = not seller.is_banned  # Toggle the ban status
        db.session.commit()
        return redirect(request.referrer)  # Redirect back to the admin panel
    flash('Unauthorized action!', 'error')
    return redirect(url_for('admin_dashboard'))


# @app.route('/admin/ban_seller/<int:seller_id>', methods=['POST'])
# @login_required
# def ban_customer(customer_id):
#     if current_user.is_admin:
#         customers = CustomerRegister.query.get_or_404(customer_id)
#         customers.is_banned = not customers.is_banned  # Toggle the ban status
#         db.session.commit()
#         return redirect(request.referrer)  # Redirect back to the admin panel
#     flash('Unauthorized action!', 'error')s
#     return redirect(url_for('admin_dashboard'))





@app.route('/register_admin', methods=['GET', 'POST'])
def register_admin():
    form = AdminRegistrationForm()

    if form.validate_on_submit():
        name = form.name.data
        username = form.username.data
        email = form.email.data
        password = form.password.data
        confirm_password = form.confirm.data
        
        # Confirm password
        if password != confirm_password:
            flash('Passwords do not match. Please try again.', 'error')
            return redirect(url_for('register_admin'))
        
        existing_user = Seller.query.filter((Seller.username == username) | (Seller.email == email)).first()
        if existing_user:
            flash('Username or email already exists. Please choose another.', 'error')
            return redirect(url_for('register_admin'))

        hashed_password = generate_password_hash(password)

        admin = Seller(
            name=name,
            username=username,
            email=email,
            password=hashed_password,
            is_admin=True
            # Add other necessary fields for admin account creation
        )
        
        try:
            db.session.add(admin)
            db.session.commit()
            flash('Admin account created successfully!', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash('An error occurred while creating the admin account. Please try again.', 'error')
            return redirect(url_for('register_admin'))

    return render_template('admin/admin_register.html', form=form)
  
