from flask import render_template,session, request,redirect,url_for,flash,current_app, jsonify
from shop import app,db,photos, search
from .models import Category,Brand,Addproduct
from .forms import Addproducts
import secrets
import os
from shop import app, db, bcrypt
from .forms import SellerRegistrationForm
from shop.customers.models import Sale, CustomerOrder
from shop.customers.forms import LoginForm
from .models import Seller, Addproduct, Category, Brand
from datetime import datetime, date
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import joinedload
from sqlalchemy import func
from collections import defaultdict
from werkzeug.security import generate_password_hash


    

# Other Seller-Related Routes
@app.route('/brands')
def brands():
    brands = Brand.query.order_by(Brand.id.desc()).all()
    return render_template('seller/brand.html', title='Brands', brands=brands)

@app.route('/categories')
def categories():
    categories = Category.query.order_by(Category.id.desc()).all()
    return render_template('seller/brand.html', title='Categories', categories=categories)

# Seller Registration Route
@app.route('/seller/register', methods=['GET', 'POST'])
def register_seller():
    form = SellerRegistrationForm()

    if form.validate_on_submit():

        # Check if the terms checkbox is selected
        if not request.form.get('terms'):
            flash('Please agree to the Terms and Conditions to proceed.', 'danger')
            return render_template('customer/register.html', title='Register user', form=form)

        try:
            hashed_password = generate_password_hash(form.password.data)
            seller = Seller(
                name=form.name.data,
                username=form.username.data,
                email=form.email.data,
                password=hashed_password
            )
            db.session.add(seller)
            db.session.commit()

            flash(f'Welcome {form.name.data}! Thanks for Registering', 'success')
            return redirect(url_for('seller_dash'))

        except SQLAlchemyError as e:
            db.session.rollback()
            flash('Error saving data. Please try again.', 'danger')
            print(f"Error: {str(e)}")

    return render_template('seller/register.html', title='Register user', form=form)




def brands():
    brands = Brand.query.join(Addproduct, (Brand.id == Addproduct.brand_id)).all()
    return brands

def categories():
    categories = Category.query.join(Addproduct,(Category.id == Addproduct.category_id)).all()
    return categories



@app.route('/seller')
@login_required
def seller_dash():
    # Retrieve products associated with the current seller
    products = Addproduct.query.filter_by(seller_id=current_user.id).all()

    # Fetch sales grouped by orders for the current seller's products
    order_sales = defaultdict(lambda: {'total_sold': 0, 'total_revenue': 0})

    sales = Sale.query.options(joinedload('product'), joinedload('order')).join(Addproduct).filter(Addproduct.seller_id == current_user.id).all()


    print("Sales data:")
    for sale in sales:
        print(f"Sale ID: {sale.id}, Product: {sale.product.name if sale.product else 'Product Not Available'}, Sale Date: {sale.sale_date}")

        order_id = sale.order_id
        quantity_sold = sale.quantity_sold
        amount_paid = sale.amount_paid

        order_sales[order_id]['total_sold'] += quantity_sold
        order_sales[order_id]['total_revenue'] += amount_paid

    print("Order Sales data:")
    for order_id, order_data in order_sales.items():
        print(f"Order ID: {order_id}, Total Sold: {order_data['total_sold']}, Total Revenue: {order_data['total_revenue']}")

    return render_template('seller/index.html', title='Seller page', products=products, order_sales=order_sales, sales=sales)




@app.route('/home')
def home():
    page = request.args.get('page',1, type=int)
    products = Addproduct.query.filter(Addproduct.stock > 0).order_by(Addproduct.id.desc()).paginate(page=page, per_page=8)
    return render_template('products/index.html', products=products,brands=brands(),categories=categories())


@app.route('/result')
def result():
    searchword = request.args.get('q')
    products = Addproduct.query.msearch(searchword, fields=['name','desc'] , limit=6)
    return render_template('products/result.html',products=products,brands=brands(),categories=categories())

@app.route('/product/<int:id>')
def single_page(id):
    product = Addproduct.query.get_or_404(id)
    return render_template('products/single_page.html',product=product,brands=brands(),categories=categories())




@app.route('/brand/<int:id>')
def get_brand(id):
    page = request.args.get('page',1, type=int)
    get_brand = Brand.query.filter_by(id=id).first_or_404()
    brand = Addproduct.query.filter_by(brand=get_brand).paginate(page=page, per_page=8)
    return render_template('products/index.html',brand=brand,brands=brands(),categories=categories(),get_brand=get_brand)


@app.route('/categories/<int:id>')
def get_category(id):
    page = request.args.get('page',1, type=int)
    get_cat = Category.query.filter_by(id=id).first_or_404()
    get_cat_prod = Addproduct.query.filter_by(category=get_cat).paginate(page=page, per_page=8)
    return render_template('products/index.html',get_cat_prod=get_cat_prod,brands=brands(),categories=categories(),get_cat=get_cat)


@app.route('/updatebrand/<int:id>',methods=['GET','POST'])
def updatebrand(id):
    if 'email' not in session:
        flash('Login first please','danger')
        return redirect(url_for('login'))
    updatebrand = Brand.query.get_or_404(id)
    brand = request.form.get('brand')
    if request.method =="POST":
        updatebrand.name = brand
        flash(f'The brand {updatebrand.name} was changed to {brand}','success')
        db.session.commit()
        return redirect(url_for('brands'))
    brand = updatebrand.name
    return render_template('products/addbrand.html', title='Udate brand',brands='brands',updatebrand=updatebrand)


@app.route('/deletebrand/<int:id>', methods=['GET', 'POST'])
def deletebrand(id):
    brand = Brand.query.get_or_404(id)
    if request.method == "POST":
        try:
            db.session.delete(brand)
            db.session.commit()  # Commit the deletion
            flash(f"The brand {brand.name} was deleted from your database", "success")
        except Exception as e:
            db.session.rollback()  # Roll back the transaction
            flash(f"An error occurred while deleting the brand: {str(e)}", "danger")
        return redirect(url_for('seller'))
    flash(f"The brand {brand.name} can't be deleted from your database", "warning")
    return redirect(url_for('seller'))

from sqlalchemy.exc import IntegrityError

@app.route('/addbrand', methods=['GET', 'POST'])
def addbrand():
    if request.method == "POST":
        if current_user.is_authenticated:
            getbrand = request.form.get('brand')
            if getbrand:  # Check if getbrand is not empty
                # Check if the brand already exists for the current seller
                existing_brand = Brand.query.filter_by(name=getbrand, seller_id=current_user.id).first()
                if existing_brand:
                    flash(f'The brand {getbrand} already exists in your database', 'danger')
                    return redirect(url_for('addbrand'))
                
                # If the brand doesn't exist, add it to the database
                brand = Brand(name=getbrand, seller_id=current_user.id)
                db.session.add(brand)
                try:
                    db.session.commit()
                    flash(f'The brand {getbrand} was added to your database', 'success')
                except IntegrityError:
                    db.session.rollback()
                    flash(f'Error: Duplicate brand {getbrand}', 'danger')
                return redirect(url_for('addbrand'))
            else:
                flash('Brand name cannot be empty.', 'danger')
                return redirect(url_for('addbrand'))  # Redirect back to the form
        else:
            flash('Please log in to add brands.', 'danger')
            return redirect(url_for('login'))  # Redirect to login if not logged in
    return render_template('products/addbrand.html', title='Add brand', brands='brands')


@app.route('/addcat', methods=['GET', 'POST'])
def addcat():
    if request.method == "POST":
        if current_user.is_authenticated:
            getcat = request.form.get('category')
            if getcat:  # Check if getcat is not empty
                # Check if the category already exists for the current seller
                existing_category = Category.query.filter_by(name=getcat, seller_id=current_user.id).first()
                if existing_category:
                    flash(f'The category {getcat} already exists in your database', 'danger')
                    return redirect(url_for('addcat'))
                
                # If the category doesn't exist, add it to the database
                category = Category(name=getcat, seller_id=current_user.id)
                db.session.add(category)
                try:
                    db.session.commit()
                    flash(f'The category {getcat} was added to your database', 'success')
                except IntegrityError:
                    db.session.rollback()
                    flash(f'Error: Duplicate category {getcat}', 'danger')
                return redirect(url_for('addcat'))
            else:
                flash('Category name cannot be empty.', 'danger')
                return redirect(url_for('addcat'))  # Redirect back to the form
        else:
            flash('Please log in to add categories.', 'danger')
            return redirect(url_for('login'))  # Redirect to login if not logged in
    return render_template('products/addbrand.html', title='Add category')





@app.route('/updatecat/<int:id>',methods=['GET','POST'])
def updatecat(id):
    if 'email' not in session:
        flash('Login first please','danger')
        return redirect(url_for('login'))
    updatecat = Category.query.get_or_404(id)
    category = request.form.get('category')  
    if request.method =="POST":
        updatecat.name = category
        flash(f'The category {updatecat.name} was changed to {category}','success')
        db.session.commit()
        return redirect(url_for('categories'))
    category = updatecat.name
    return render_template('products/addbrand.html', title='Update cat',updatecat=updatecat)



@app.route('/deletecat/<int:id>', methods=['POST'])
def deletecat(id):
    category = Category.query.get_or_404(id)
    associated_products = Addproduct.query.filter_by(category_id=id).all()
    
    if request.method == "POST":
        try:
            for product in associated_products:
                db.session.delete(product)
            db.session.delete(category)
            db.session.commit()
            flash(f"The category {category.name} and its associated products were deleted from your database", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error deleting the category and its associated products: {str(e)}", "danger")
        return redirect(url_for('seller'))
    flash(f"The category {category.name} and its associated products can't be deleted from your database", "warning")
    return redirect(url_for('seller'))




@app.route('/addproduct', methods=['GET', 'POST'])
@login_required
def addproduct():
    form = Addproducts(request.form)
    brands = Brand.query.all()
    categories = Category.query.all()

    if request.method == "POST" and 'image_1' in request.files:
        if current_user.is_authenticated:
            seller_id = current_user.id
            name = form.name.data
            price = form.price.data
            discount = form.discount.data
            stock = form.stock.data
            colors = form.colors.data
            desc = form.discription.data
            category = int(request.form.get('category'))
            brand = int(request.form.get('brand'))
            image_1 = photos.save(request.files.get('image_1'), name=secrets.token_hex(10) + ".")
            image_2 = photos.save(request.files.get('image_2'), name=secrets.token_hex(10) + ".")
            image_3 = photos.save(request.files.get('image_3'), name=secrets.token_hex(10) + ".")

            # Create the Addproduct instance with the seller's ID
            addproduct = Addproduct(
                name=name,
                price=price,
                discount=discount,
                stock=stock,
                colors=colors,
                desc=desc,
                category_id=category,
                brand_id=brand,
                seller_id=seller_id,  # Set the seller ID for the product
                image_1=image_1,
                image_2=image_2,
                image_3=image_3
            )

            db.session.add(addproduct)
            db.session.commit()

            # Create a Sale instance associated with the added product and its seller
            if addproduct:
                sale = Sale(
                    product_id=addproduct.id,  # Assuming 'product_id' is the reference to Addproduct's ID
                    seller_id=addproduct.seller_id,  # Use the seller_id from the added product
                    quantity_sold=0,  # Set initial values for quantity_sold and amount_paid
                    amount_paid=0.0,  # You might update these later depending on the sales
                )
                db.session.add(sale)
                db.session.commit()
                flash(f'The product {name} was added in the database along with the sale', 'success')
                return redirect(url_for('seller_dash'))
            else:
                flash('Failed to add the product', 'error')
                return redirect(url_for('seller_dash'))
        else:
            flash('You need to be logged in as a seller to add a product.', 'error')
            return redirect(url_for('seller_login'))  # Redirect to the seller login page if not logged in

    return render_template('products/addproduct.html', form=form, title='Add a Product', brands=brands, categories=categories)





@app.route('/updateproduct/<int:id>', methods=['GET','POST'])
def updateproduct(id):
    form = Addproducts(request.form)
    product = Addproduct.query.get_or_404(id)
    brands = Brand.query.all()
    categories = Category.query.all()
    brand = request.form.get('brand')
    category = request.form.get('category')
    if request.method =="POST":
        product.name = form.name.data 
        product.price = form.price.data
        product.discount = form.discount.data
        product.stock = form.stock.data 
        product.colors = form.colors.data
        product.desc = form.discription.data
        product.category_id = category
        product.brand_id = brand
        if request.files.get('image_1'):
            try:
                os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_1))
                product.image_1 = photos.save(request.files.get('image_1'), name=secrets.token_hex(10) + ".")
            except:
                product.image_1 = photos.save(request.files.get('image_1'), name=secrets.token_hex(10) + ".")
        if request.files.get('image_2'):
            try:
                os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_2))
                product.image_2 = photos.save(request.files.get('image_2'), name=secrets.token_hex(10) + ".")
            except:
                product.image_2 = photos.save(request.files.get('image_2'), name=secrets.token_hex(10) + ".")
        if request.files.get('image_3'):
            try:
                os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_3))
                product.image_3 = photos.save(request.files.get('image_3'), name=secrets.token_hex(10) + ".")
            except:
                product.image_3 = photos.save(request.files.get('image_3'), name=secrets.token_hex(10) + ".")

        flash('The product was updated','success')
        db.session.commit()
        return redirect(url_for('seller'))
    form.name.data = product.name
    form.price.data = product.price
    form.discount.data = product.discount
    form.stock.data = product.stock
    form.colors.data = product.colors
    form.discription.data = product.desc
    brand = product.brand.name
    category = product.category.name
    return render_template('products/addproduct.html', form=form, title='Update Product',getproduct=product, brands=brands,categories=categories)


@app.route('/deleteproduct/<int:id>', methods=['POST'])
def deleteproduct(id):
    product = Addproduct.query.get_or_404(id)
    if request.method == "POST":
        try:
            os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_1))
            os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_2))
            os.unlink(os.path.join(current_app.root_path, "static/images/" + product.image_3))
            db.session.delete(product)
            db.session.commit()  # Commit the deletion
            flash(f'The product {product.name} was deleted from your record', 'success')
        except Exception as e:
            db.session.rollback()  # Roll back the transaction
            flash(f'An error occurred while deleting the product: {str(e)}', 'danger')
        return redirect(url_for('seller'))
    flash(f'Can not delete the product', 'warning')
    return redirect(url_for('seller'))


@app.route('/seller/logout')
@login_required
def seller_logout():
    logout_user()
    flash('You have been logged out', 'success')
    return redirect(url_for('home'))
