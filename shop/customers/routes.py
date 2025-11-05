from flask import render_template,session, request,redirect,url_for,flash,current_app,make_response, abort, jsonify
from flask_login import login_required, current_user, logout_user, login_user
from shop import app,db,photos, search,bcrypt,login_manager
from .forms import CustomerRegisterForm, LoginForm
from .models import CustomerRegister
from shop.customers.models import CustomerOrder, Sale
from shop.seller.models import Seller, Addproduct
from shop.customers.forms import LoginForm, ForgotPasswordForm, VerifyOTPForm
import secrets
import os
import pdfkit
from sqlalchemy.exc import SQLAlchemyError
from decimal import Decimal
from flask import request
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy.exc import IntegrityError 
import json
from decimal import Decimal
from datetime import datetime, timedelta
from shop.seller.forms import SellerRegistrationForm
from werkzeug.utils import secure_filename
import random





@app.route('/customer/<int:customer_id>', methods=['GET', 'POST'])
def customer_info(customer_id):
    customer = CustomerRegister.query.get(customer_id)
    if not customer:
        return jsonify({'message': 'Customer not found'}), 404

    if request.method == 'GET':
        return render_template('customer/change_info.html', customer=customer)
    
    elif request.method == 'POST':
        customer.name = request.form['name']
        customer.username = request.form['username']
        customer.email = request.form['email']
        customer.country = request.form['country']
        customer.city = request.form['city']
        customer.contact = request.form['contact']
        customer.address = request.form['address']
        customer.zipcode = request.form['zipcode']

        # Handle profile picture upload
        if 'profile_picture' in request.files:
            profile_picture = request.files['profile_picture']
            if profile_picture.filename != '':
                filename = secure_filename(profile_picture.filename)
                profile_picture.save(os.path.join(app.config['UPLOADED_PHOTOS_DEST'], filename))
                customer.profile = filename  # Update the profile picture filename in the database

        db.session.commit()
        return redirect(url_for('home'))


@app.route('/transactions/<int:customer_id>')
def display_transactions(customer_id):
    # Fetch recent transactions for the given customer_id
    recent_transactions = CustomerOrder.get_recent_transactions(customer_id)

    # Fetching the expected arrival for the customer's first order (just an example)
    first_order = CustomerOrder.get_first_order(customer_id)
    expected_arrival = first_order.expected_arrival if first_order else None

    # Render the transactions on transaction.html along with expected arrival
    return render_template('customer/transaction.html', transactions=recent_transactions, expected_arrival=expected_arrival)









@app.route('/payment', methods=['POST'])
@login_required
def payment():
    try:
        invoice = request.form.get('invoice')
        amount = Decimal(request.form.get('amount'))
        payment_method = request.form.get('payment_method')

        # Retrieve the customer
        customer = CustomerRegister.query.get(current_user.id)
        customer_budget = Decimal(customer._budget) if customer and customer._budget else Decimal(0)

        with db.session.begin_nested():
            if payment_method == 'credits':
                if customer_budget >= amount:
                    # Deduct the amount from customer's credits
                    customer._budget = str(customer_budget - amount)
                    expected_arrival_days = 5  # Change this according to your business logic
                    order = CustomerOrder.query.filter_by(customer_id=current_user.id, invoice=invoice).first()
                    if order:
                        order.expected_arrival = datetime.utcnow() + timedelta(days=expected_arrival_days)
                        order.status = 'Paid'
                    else:
                        flash('Order not found', 'error')
                        return redirect(url_for('getCart'))

                # Reduce product stock and create Sale records
                for product_id, product_info in order.orders.items():
                    product = Addproduct.query.get(product_id)
                    if product:
                        quantity_ordered = product_info.get('quantity', 0)
                        if product.stock >= quantity_ordered:
                            product.stock -= quantity_ordered
                            sale = Sale(
                                product_id=product_id,
                                seller_id=product.seller_id,
                                order_id=order.id,
                                quantity_sold=quantity_ordered,
                                amount_paid=amount
                            )
                            db.session.add(sale)
                        else:
                            flash(f'Insufficient stock for product: {product.name}', 'error')
                            return redirect(url_for('orders', invoice=invoice))
                    else:
                        flash('Product not found', 'error')
                        return redirect(url_for('orders', invoice=invoice))
            else:
                flash('Invalid payment method', 'error')
                return redirect(url_for('orders', invoice=invoice))

        db.session.commit()
        return redirect(url_for('thanks'))

    except SQLAlchemyError as e:
        db.session.rollback()
        flash('Payment processing failed', 'error')
        app.logger.error(f'Payment processing failed for invoice {invoice}: {str(e)}')

    except Exception as e:
        db.session.rollback()
        flash(f'Payment processing failed: {str(e)}', 'error')
        app.logger.error(f'Payment processing failed for invoice {invoice}: {str(e)}')

    return redirect(url_for('orders', invoice=invoice))







@app.route('/thanks')
def thanks():
    return render_template('customer/thank.html')


from sqlalchemy.exc import SQLAlchemyError  # Import SQLAlchemy error handling

@app.route('/customer/register', methods=['GET', 'POST'])
def customerRegister():
    form = CustomerRegisterForm(request.form)

    if form.validate_on_submit():

       if form.validate_on_submit():
        # Check if the terms checkbox is selected
        if not request.form.get('terms'):
            flash('Please agree to the Terms and Conditions to proceed.', 'danger')
            return render_template('customer/register.html', title='Register user', form=form)

        try:
            hashed_password = generate_password_hash(form.password.data)
            customer = CustomerRegister(
                name=form.name.data,
                username=form.username.data,
                email=form.email.data,
                password=hashed_password,
                country=form.country.data,
                city=form.city.data,
                contact=form.contact.data,
                address=form.address.data,
                zipcode=form.zipcode.data
            )
            db.session.add(customer)
            db.session.commit()

            login_user(customer)
            flash(f'Welcome {form.name.data}! Thanks for Registering', 'success')
            return redirect(url_for('home'))

        except SQLAlchemyError as e:
            db.session.rollback()  # Roll back the session in case of an error
            flash('Error saving data. Please try again.', 'danger')
            print(f"Error: {str(e)}")  # Log the error for debugging purposes

    return render_template('customer/register.html', title='Register user', form=form)


@app.route('/terms_conditions', methods=['GET'])
def terms_conditions():
    # Here, render a template that displays your terms and conditions
    return render_template('customer/terms_condition.html')





@app.route('/customer/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data
        password = form.password.data

        # Attempt to find a CustomerRegister with the provided email
        customer = CustomerRegister.query.filter_by(email=email).first()

        if customer and check_password_hash(customer.password, password):
            # Login the customer if the email and password match
            login_user(customer)
            flash('Logged in successfully as a customer!', 'success')
            return redirect(url_for('home'))

        # If no customer found, attempt to find a Seller with the provided email
        seller = Seller.query.filter_by(email=email).first()

        if seller and check_password_hash(seller.password, password):
            if seller.is_banned:
                flash('Your account has been banned. Please contact support for assistance.', 'danger')
                return redirect(url_for('login'))  # Redirect to login page after showing the banned message

            # Login the seller if the email and password match and the account is not banned
            login_user(seller)
            flash('Logged in successfully as a seller!', 'success')

            if seller.is_admin:  # Check if the seller is an admin
                return redirect(url_for('admin_dashboard'))  # Redirect to admin dashboard

            return redirect(url_for('seller_dash'))  # Redirect to seller dashboard

        # If neither a customer nor a seller match, show an error message
        flash('Invalid email or password', 'danger')

    return render_template('customer/login.html', form=form)







def generate_otp():
    return str(random.randint(1000, 9999))


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()  # Instantiate your form
    verify_otp_form = VerifyOTPForm()  # Instantiate the VerifyOTPForm

    if form.validate_on_submit():
        mobile_number = form.mobile_number.data
        user = CustomerRegister.query.filter_by(contact=mobile_number).first()
        if user:
            # Generate and send OTP to the user
            generated_otp = generate_otp()
            # For demonstration purposes, print the OTP; in production, send it via SMS or email
            print(f"OTP for {mobile_number} is: {generated_otp}")
            # Redirect to the verify_otp route with mobile number
            return redirect(url_for('verify_otp', mobile_number=mobile_number))
        else:
            return "User not found. Please check the mobile number."

    return render_template('customer/forgot_password.html', form=form, verify_otp_form=verify_otp_form)

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    mobile_number = request.args.get('mobile_number')
    user = CustomerRegister.query.filter_by(contact=mobile_number).first()
    verify_otp_form = VerifyOTPForm(request.form)  # Pass the data from the request to the form

    if verify_otp_form.validate_on_submit():
        user_entered_otp = verify_otp_form.otp.data

        if user and user.verify_otp(user_entered_otp):
            # OTP matches, allow the user to reset the password
            return render_template('customer/reset_password.html', mobile_number=mobile_number)
        else:
            # OTP does not match, handle the error accordingly
            return "OTP is incorrect. Please try again."

    # Pass verify_otp_form instead of form
    return render_template('customer/verify_otp.html', verify_otp_form=verify_otp_form, mobile_number=mobile_number)


  










@app.route('/customer/logout')
def customer_logout():
    logout_user()
    return redirect(url_for('home'))

def updateshoppingcart():
    for key, shopping in session['Shoppingcart'].items():
        session.modified = True
        del shopping['image']
        del shopping['colors']
    return updateshoppingcart

@app.route('/getorder')
@login_required
def get_order():
    if current_user.is_authenticated:
        customer_id = current_user.id
        invoice = secrets.token_hex(5)

        try:
            if 'Shoppingcart' in session and session['Shoppingcart']:
                # Assuming your CustomerOrder model has an 'orders' field
                order = CustomerOrder(
                    invoice=invoice,
                    customer_id=customer_id,
                    orders=session['Shoppingcart']
                )
                db.session.add(order)
                db.session.commit()
                session.pop('Shoppingcart')
                flash('Your order has been sent successfully', 'success')
                return redirect(url_for('orders', invoice=invoice))
            else:
                flash('Your shopping cart is empty', 'warning')
                return redirect(url_for('getCart'))

        except Exception as e:
            print(e)
            flash('Something went wrong while getting the order', 'danger')
            return redirect(url_for('getCart'))

    else:
        # Handle case where user is not authenticated
        return redirect(url_for('login'))
        


@app.route('/orders/<invoice>')
@login_required
def orders(invoice):
    if current_user.is_authenticated:
        grandTotal = 0
        subTotal = 0
        customer_id = current_user.id
        customer = CustomerRegister.query.filter_by(id=customer_id).first()
        
        # Fetch the order based on the invoice
        orders = CustomerOrder.query.filter_by(customer_id=customer_id, invoice=invoice).order_by(CustomerOrder.id.desc()).first()

        if orders and orders.orders:
            for key, product in orders.orders.items():
                # Set default values
                discount = 0
                price = 0
                quantity = 0

                # Extract necessary information from the 'product'
                if isinstance(product, dict):
                    discount = product.get('discount', 0)
                    price = product.get('price', 0)
                    quantity = product.get('quantity', 0)
                elif isinstance(product, (int, float)):
                    price = float(product)

                # Check for None values in price or quantity
                if price is None or quantity is None:
                    continue

                # Calculate discount and subtotal for each product
                discount_amount = (discount / 100) * price
                subTotal += (price * quantity) - discount_amount

            # Calculate tax and grand total outside the loop
            tax = ("%.2f" % (0.06 * subTotal))
            grandTotal = float("%.2f" % (subTotal + float(tax)))

        else:
            flash('Order not found or empty', 'warning')
            return redirect(url_for('getCart'))

    else:
        return redirect(url_for('login'))
    
    return render_template('customer/order.html', invoice=invoice, tax=tax, subTotal=subTotal, grandTotal=grandTotal, customer=customer, orders=orders)






@app.route('/get_pdf/<invoice>', methods=['POST'])
@login_required
def get_pdf(invoice):
    if current_user.is_authenticated:
        grandTotal = 0
        subTotal = 0
        customer_id = current_user.id
        customer = CustomerRegister.query.filter_by(id=customer_id).first()
        orders = CustomerOrder.query.filter_by(customer_id=customer_id, invoice=invoice).order_by(CustomerOrder.id.desc()).first()
        for _key, product in orders.orders.items():
            discount = (product['discount'] / 100) * float(product['price'])
            subTotal += float(product['price']) * int(product['quantity'])
            subTotal -= discount
            tax = ("%.2f" % (.06 * float(subTotal)))
            grandTotal = float("%.2f" % (1.06 * subTotal))

        rendered = render_template('customer/pdf.html', invoice=invoice, tax=tax, grandTotal=grandTotal, customer=customer, orders=orders)
        pdfkit_config = pdfkit.configuration(wkhtmltopdf='C:/Program Files/wkhtmltopdf/bin/wkhtmltopdf.exe')  # Replace with the actual path to wkhtmltopdf
        pdf = pdfkit.from_string(rendered, False, configuration=pdfkit_config)
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = 'inline; filename=' + invoice + '.pdf'
        return response
    return redirect(url_for('orders', invoice=invoice))




