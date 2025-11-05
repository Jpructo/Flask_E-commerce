from shop import db, login_manager
from datetime import datetime, timedelta
from flask_login import UserMixin
import json
from shop.seller.models import Seller,Addproduct
from sqlalchemy import desc
import random 




@login_manager.user_loader
def load_user(user_id):
    # Attempt to load a User based on the user_id
    user_models = [CustomerRegister, Seller]

    for model in user_models:
        user = model.query.get(int(user_id))
        if user:
            return user

    # Check if the user is an admin based on the Seller model's is_admin field
    user = Seller.query.get(int(user_id))
    if user and user.is_admin:
        return user  # Return the Seller object if the user is an admin

    return None




class CustomerRegister(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key= True, autoincrement=True)
    name = db.Column(db.String(50), unique= False)
    username = db.Column(db.String(50), unique= True)
    email = db.Column(db.String(50), unique= True)
    password = db.Column(db.String(200), unique= False)
    country = db.Column(db.String(50), unique= False)
    # state = db.Column(db.String(50), unique= False)
    city = db.Column(db.String(50), unique= False)
    contact = db.Column(db.String(50), unique= False)
    address = db.Column(db.String(50), unique= False)
    zipcode = db.Column(db.String(50), unique= False)
    profile = db.Column(db.String(200), unique= False , default='profile.jpg')
    date_created = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    _budget = db.Column('budget', db.String(20), nullable=False, default='1000.00')


    otp = db.Column(db.String(4), default=None)  # Field to store the OTP

    def generate_otp(self):
        return str(random.randint(1000, 9999))

    def send_otp(self):
        generated_otp = self.generate_otp()
        self.otp = generated_otp  # Update the user's OTP field in the database
        db.session.commit()
        return generated_otp

    def verify_otp(self, user_entered_otp):
        if self.otp and user_entered_otp == self.otp:
            # Reset the OTP field in the database after successful verification
            self.otp = None
            db.session.commit()
            return True
        return False
    
    


    @property
    def prettier_budget(self):
        # Assuming your budget is in the format '1000.00'
        parts = self._budget.split('.')
        if len(parts[0]) >= 4:
            return f'₱{parts[0][:-3]},{parts[0][-3:]}.{parts[1]}'
        else:
            return f"₱{self._budget}"

class JsonEcodedDict(db.TypeDecorator):
    impl = db.Text
    def process_bind_param(self, value, dialect):
        if value is None:
            return '{}'
        else:
            return json.dumps(value)
    def process_result_value(self, value, dialect):
        if value is None:
            return {}
        else:
            return json.loads(value)

class CustomerOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice = db.Column(db.String(20), unique=True, nullable=False)
    status = db.Column(db.String(20), default='Pending', nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer_register.id'), nullable=False)   
    date_created = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    orders = db.Column(JsonEcodedDict)
    expected_arrival = db.Column(db.DateTime)
    

    def set_expected_arrival(self, days):
        self.expected_arrival = datetime.utcnow() + timedelta(days=days)
        db.session.commit()

    @classmethod
    def get_first_order(cls, customer_id):
        # Retrieve the first order for a specific customer
        return cls.query.filter_by(customer_id=customer_id).order_by(cls.date_created).first()

    # Establishing the relationship with CustomerRegister model
    customer = db.relationship('CustomerRegister', backref='orders', lazy=True)

    # Establishing the relationship with Sale
    order_sales = db.relationship('Sale', backref='customer_order_backref', lazy=True)
    
    @classmethod
    def get_recent_transactions(cls, customer_id, limit=5):
        # Retrieve recent transactions for a specific customer
        return cls.query.filter_by(customer_id=customer_id).order_by(desc(cls.date_created)).limit(limit).all()
    



    def __repr__(self):
        return '<CustomerOrder %r>' % self.invoice


class Sale(db.Model):
    __tablename__ = 'sale'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('addproduct.id'), nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey('seller.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('customer_order.id'), nullable=True)
    sale_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    quantity_sold = db.Column(db.Integer, nullable=False)
    amount_paid = db.Column(db.Numeric(10, 2), nullable=False)

    product = db.relationship('Addproduct', backref='sales', lazy=True)
    seller = db.relationship('Seller', backref='sales')
    order = db.relationship('CustomerOrder', backref='sales', lazy=True)

    def __repr__(self):
        return f"Sale ID: {self.id} - Product ID: {self.product_id} - Seller ID: {self.seller_id} - Date: {self.sale_date}"





db.create_all()




    


