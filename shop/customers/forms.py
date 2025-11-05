from wtforms import Form, StringField, TextAreaField, PasswordField,SubmitField,validators, ValidationError
from flask_wtf.file import FileRequired,FileAllowed, FileField
from flask_wtf import FlaskForm
from .models import CustomerRegister
from wtforms import DecimalField
from wtforms.validators import DataRequired, Email, Length, Regexp



class CustomerRegisterForm(FlaskForm):
    name = StringField('Name', [validators.Length(min=4, max=25)])
    username = StringField('Username', [validators.Length(min=4, max=25)])
    email = StringField('Email Address', [validators.Length(min=6, max=35)])
    password = PasswordField('Password', [
        validators.DataRequired(),
        validators.EqualTo('confirm', message='Passwords must match')
    ])
    confirm = PasswordField('Repeat Password')
    country = StringField('Country: ', [validators.DataRequired()])
    city = StringField('City: ', [validators.DataRequired()])
    contact = StringField('Contact: ', [validators.DataRequired()])
    address = StringField('Address: ', [validators.DataRequired()])
    zipcode = StringField('Zip code: ', [validators.DataRequired()])
   

    profile = FileField('Profile', validators=[FileAllowed(['jpg','png','jpeg','gif'], 'Image only please')])


    def validate_username(self, username):
        if CustomerRegister.query.filter_by(username=username.data).first():
            raise ValidationError("This username is already in use!")
        
    def validate_email(self, email):
        if CustomerRegister.query.filter_by(email=email.data).first():
            raise ValidationError("This email address is already in use!")
    


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[validators.Email(), validators.DataRequired()])
    password = PasswordField('Password', validators=[validators.DataRequired()])



class ForgotPasswordForm(FlaskForm):
    mobile_number = StringField(
        'Mobile Number',
        validators=[
            DataRequired(),
            Length(min=10, max=15, message='Mobile number must be between 10 and 15 digits.'),
            Regexp('^[0-9]*$', message='Mobile number must contain only numbers.')
        ]
    )
    submit = SubmitField('Submit')



class VerifyOTPForm(FlaskForm):
    otp = StringField(
        'Enter OTP',
        validators=[
            DataRequired(),
            Length(min=4, max=4, message='OTP must be 4 characters.'),
            Regexp('^[0-9]*$', message='OTP must contain only numbers.')
        ]
    )
    submit = SubmitField('Verify OTP')    

