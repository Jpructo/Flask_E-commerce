from flask import render_template,session, request,redirect,url_for,flash,current_app
from shop import db , app
from shop.seller.models import Addproduct
from shop.seller.routes import brands, categories
import json

# Utility function to merge dictionaries
def merge_dicts(dict1, dict2):
    if isinstance(dict1, dict) and isinstance(dict2, dict):
        for key, value in dict2.items():
            if key in dict1 and isinstance(dict1[key], dict) and isinstance(value, dict):
                for k, v in value.items():
                    if k == 'quantity':
                        dict1[key][k] += v
                    else:
                        dict1[key][k] = v
            else:
                dict1[key] = value
    return dict1




@app.route('/addcart', methods=['POST'])
def AddCart():
    try:
        product_id = request.form.get('product_id')
        quantity = int(request.form.get('quantity'))
        color = request.form.get('colors')
        product = Addproduct.query.filter_by(id=product_id).first()

        if request.method == "POST":
            if product.stock < quantity:
                flash('Insufficient stock for this product', 'error')
                return redirect('AddCart')
            
            item = {
                product_id: {
                    'name': product.name,
                    'price': float(product.price),
                    'discount': product.discount,
                    'color': color,
                    'quantity': quantity,
                    'image': product.image_1,
                    'colors': product.colors
                }
            }

            if 'Shoppingcart' in session:
                if product_id in session['Shoppingcart']:
                    session['Shoppingcart'][product_id]['quantity'] += quantity
                else:
                    session['Shoppingcart'] = merge_dicts(session['Shoppingcart'], item)
            else:
                session['Shoppingcart'] = item

    except Exception as e:
        print(e)
    
    return redirect(request.referrer)


# Route for displaying the cart
@app.route('/carts')
def getCart():
    if 'Shoppingcart' not in session or not isinstance(session['Shoppingcart'], dict) or len(session['Shoppingcart']) <= 0:
        return redirect(url_for('home'))

    subtotal = 0
    for key, product in session['Shoppingcart'].items():
        if isinstance(product, dict) and all(key in product for key in ['discount', 'price', 'quantity']):
            try:
                product_id = key  # Assuming the product ID is used as the key in the shopping cart
                quantity = int(product['quantity'])
                
                # Check if the product exists in the database
                product_data = Addproduct.query.filter_by(id=product_id).first()
                if product_data and product_data.stock >= quantity:
                    discount = (product['discount'] / 100) * float(product['price'])
                    subtotal += float(product['price']) * quantity
                    subtotal -= discount
                else:
                    flash(f'Insufficient stock for product: {product_data.name}', 'error')
                    # Redirect the user to some page indicating the error (you can modify this)
                    return redirect(url_for('home'))

            except (ValueError, TypeError, KeyError) as e:
                print(f"Error processing product: {e}")

    # Calculate tax based on subtotal
    tax = "%.2f" % (0.06 * float(subtotal))

    # Calculate grand total based on subtotal and tax
    grand_total = float("%.2f" % (1.06 * subtotal))

    return render_template('products/carts.html', tax=tax, grand_total=grand_total, brands=brands(), categories=categories())




@app.route('/updatecart/<int:code>', methods=['POST'])
def updatecart(code):
    if 'Shoppingcart' not in session or len(session['Shoppingcart']) <= 0:
        return redirect(url_for('home'))

    if request.method == "POST":
        quantity = request.form.get('quantity')
        color = request.form.get('color')

        try:
            print(f"Raw quantity: {quantity}")
            quantity = int(quantity)
            print(f"Parsed quantity: {quantity}")

            if quantity <= 0:
                flash('Quantity must be a positive number!', 'error')
                return redirect(url_for('getCart'))

            product = Addproduct.query.filter_by(id=code).first()
            if product and quantity <= product.stock:
                session.modified = True
                for key, item in session['Shoppingcart'].items():
                    if int(key) == code:
                        item['quantity'] = quantity
                        item['color'] = color
                        flash('Item is updated!')
                        return redirect(url_for('getCart'))

                flash('Item not found in cart!', 'error')
                return redirect(url_for('getCart'))
            else:
                flash('Insufficient stock or invalid quantity for this item!', 'error')
                return redirect(url_for('getCart'))

        except (TypeError, ValueError) as e:
            print(f"Error: {e}")
            flash('Invalid quantity value!', 'error')
            return redirect(url_for('getCart'))

    return redirect(url_for('getCart'))





@app.route('/deleteitem/<int:id>')
def deleteitem(id):
    if 'Shoppingcart' not in session or len(session['Shoppingcart']) <= 0:
        return redirect(url_for('home'))
    try:
        session.modified = True
        for key , item in session['Shoppingcart'].items():
            if int(key) == id:
                session['Shoppingcart'].pop(key, None)
                return redirect(url_for('getCart'))
    except Exception as e:
        print(e)
        return redirect(url_for('getCart'))


@app.route('/clearcart')
def clearcart():
    try:
        session.pop('Shoppingcart', None)
        return redirect(url_for('home'))
    except Exception as e:
        print(e)
