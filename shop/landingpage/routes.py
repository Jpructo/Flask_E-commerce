from flask import render_template, redirect, url_for
from shop import app
import os


@app.route('/')
def landingpage():
    # Your landing page logic here
    return render_template('landingpage.html')

@app.route('/homepage/')
def homepage():
    return redirect(url_for('landingpage'))
