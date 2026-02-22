from flask import Blueprint, current_app, render_template, request, flash, redirect, url_for
from .models import User, Customer, Restaurant, Oeffnungszeit, Image
from  . import db
from flask_login import login_user, login_required, logout_user, current_user
import os
import datetime
from werkzeug.utils import secure_filename


auth = Blueprint('auth', __name__)

@auth.route('/login', methods = ['GET', 'POST'])
def login ():
    exampleTime = datetime.time(12,30)
    print(exampleTime)

    stringTime = exampleTime.strftime('%H:%M')
    print(stringTime)

    timeFormat = '%H:%M'
    timeTime = datetime.datetime.strptime(stringTime, timeFormat).time()
    print(timeTime)

    today = datetime.datetime.today()
    print(today.weekday())

    if request.method == 'POST':
        email = request.form.get('email')
        passwort = request.form.get('passwort')

        customer = Customer.query.filter_by(email=email).first()
        restaurant = Restaurant.query.filter_by(email=email).first()
        if customer:
            if (customer.passwort == passwort):
                flash('Sie wurden erfolgreich eingeloggt!', category = 'success')
                login_user(customer, remember=True)
                return redirect(url_for('views.home'))
            else: 
                flash('Falsches Passwort, versuchen Sie es nochmal!', category = 'error')
        elif restaurant:
            if (restaurant.passwort == passwort):
                login_user(restaurant, remember=True)
                flash('Sie wurden erfolgreich eingeloggt!', category = 'success')
                return redirect(url_for('views.homeRestaurant')) # eigene Homepage
            else: 
                flash('Falsches Passwort, versuchen Sie es nochmal!', category = 'error')
        else: flash('Email existiert nicht.', category = 'error')

    return render_template("login.html", user=current_user)


@auth.route('/logout')
@login_required
def logout ():
    logout_user()
    return redirect(url_for('auth.login'))

@auth.route('/check')
def check ():
    return render_template("customerOrRestaurant.html", user=current_user)

@auth.route('/registerCustomer', methods = ['GET', 'POST'])
def registerCustomer ():

    form_data = {
        'vorname': '',
        'nachname': '',
        'straße': '',
        'hausnummer': '',        
        'plz': '',
        'email': '',
        'passwort': ''
    }


    if request.method == 'POST':
        form_data['vorname'] = request.form.get('vorname')
        form_data['nachname'] = request.form.get('nachname')
        form_data['straße'] = request.form.get('straße')
        form_data['hausnummer'] = request.form.get('hausnummer')
        form_data['plz'] = request.form.get('plz')
        form_data['email'] = request.form.get('email')
        form_data['passwort'] = request.form.get('passwort')

        vorname = form_data['vorname']
        nachname = form_data['nachname']
        straße = form_data['straße']
        hausnummer = form_data['hausnummer']
        plz = form_data['plz']
        email = form_data['email']
        passwort = form_data['passwort']

        customer = User.query.filter_by(email=email).first()
        if customer:
            flash('Email existiert bereits.', category = 'error')
            
        if len(vorname) < 2:
            flash('Vorname muss mindestens 2 Zeichen haben.', category='error')
            
        if len(nachname) < 2:
            flash('Nachname muss mindestens 2 Zeichen haben.', category='error')
            
        if len(straße) < 2:
            flash('Straße muss mindestens 2 Zeichen haben.', category='error')
            
        if len(hausnummer) < 1:
            flash('Hausnummer muss mindestens 1 Zeichen haben.', category='error')
            
        if (not plz.isnumeric()):
            flash("Die Postleitzahl darf nur aus Zahlen bestehen", category="error")
        elif len(plz) != 5:
            flash('Postleitzahl muss genau 5 Zeichen haben.', category='error')     
            if(int(plz) <= 0):
                flash('Geben Sie eine gültige Postleitzahl ein!', category='error')
            
        if len(email) < 4:
            flash('Email muss mindestens 4 Zeichen haben.', category='error')
            
        if len(passwort) < 7:
            flash('Passwort muss mindestens 7 Zeichen haben.', category='error')
            
        if (not customer) and (len(vorname) >= 2) and (len(nachname) >= 2) and (len(straße) >= 2) and (len(hausnummer) >= 1) and (len(plz) == 5) and (int(plz) > 0) and (len(email) >= 4) and (len(passwort) >= 7):
            #new_user = User(email=email, passwort=passwort, straße=straße, hausnummer=hausnummer, plz=plz, flag = "Customer")
            #db.session.add(new_user)
            new_customer = Customer(email=email, passwort=passwort, straße=straße, hausnummer=hausnummer, plz=plz, flag = "Customer", vorname=vorname, nachname=nachname)
            db.session.add(new_customer)
            db.session.commit()
            new_user = User.query.filter_by(email=email).first()
            login_user(new_user, remember=True)
            flash('Nutzeraccount wurde erfolgreich erstellt!', category='success')
            return redirect(url_for('views.home'))
            
    return render_template("registerCustomer.html",user=current_user, form_data=form_data)

@auth.route('/upload')
def upload(file):
    if not file:
        return None
    
    filename = secure_filename(file.filename)
    mimetype = file.mimetype
    file_data = file.read() # Read the file data
    if not mimetype in ['image/jpeg', 'image/png', 'image/gif']:
        flash("Nicht unterstütztes Bildformat", category="error")
    else:    
        new_image = Image(name=filename, data=file_data, mimetype=mimetype)
        db.session.add(new_image)
        db.session.commit()
        return new_image.id # for reference purposes


@auth.route('/registerRestaurant', methods = ['GET', 'POST'])
def registerRestaurant ():

    form_data = {
        'restaurantName': '',
        'beschreibung': '',
        'straße': '',
        'hausnummer': '',        
        'plz': '',
        'email': '',
        'passwort': '',
        'bild': ''
    }


    if request.method == 'POST':
        form_data['restaurantName'] = request.form.get('restaurantName')
        form_data['beschreibung'] = request.form.get('beschreibung')
        form_data['straße'] = request.form.get('straße')
        form_data['hausnummer'] = request.form.get('hausnummer')
        form_data['plz'] = request.form.get('plz')
        form_data['email'] = request.form.get('email')
        form_data['passwort'] = request.form.get('passwort')
        form_data['bild']= request.files.get('bild')

        restaurantName = request.form.get('restaurantName')
        beschreibung = request.form.get('beschreibung')
        straße = request.form.get('straße')
        hausnummer = request.form.get('hausnummer')
        plz = request.form.get('plz')
        email = request.form.get('email')
        passwort = request.form.get('passwort')
        bild = request.files.get('bild')
           
        restaurant = User.query.filter_by(email=email).first()

        if restaurant:
            flash('Email existiert bereits.', category = 'error')
            
        if len(restaurantName) < 2:
            flash('Restaurantname muss mindestens 2 Zeichen haben.', category='error')
            
        if len(beschreibung) < 2:
            flash('Beschreibung muss mindestens 2 Zeichen haben.', category='error')
            
        if len(straße) < 2:
            flash('Straße muss mindestens 2 Zeichen haben.', category='error')
            
        if len(hausnummer) < 1:
            flash('Hausnummer muss mindestens 1 Zeichen haben.', category='error')
            
        if not plz.isnumeric():
            flash("Die Postleitzahl darf nur aus Zahlen bestehen", category="error")

        elif len(plz) != 5:
            flash('Postleitzahl muss genau 5 Zeichen haben.', category='error')     
            if(int(plz) <= 0):
                flash('Geben Sie eine gültige Postleitzahl ein!', category='error')
            
        if len(email) < 4:
            flash('Email muss mindestens 4 Zeichen haben.', category='error')
            
        if len(passwort) < 7:
            flash('Passwort muss mindestens 7 Zeichen haben.', category='error')

        if (not restaurant) and (len(restaurantName) >= 2) and (len(beschreibung) >= 2) and (len(straße) >= 2) and (len(hausnummer) >= 1) and (len(plz) == 5) and (int(plz) > 0) and (len(email) >= 4) and (len(passwort) >= 7):  
            # True = Customer, False = Restaurant
            #new_user = User(email=email, passwort=passwort, straße=straße, hausnummer=hausnummer, plz=plz, flag = "Restaurant")
            #db.session.add(new_user)
            #db.session.commit()

            
            if bild and bild.filename!= '':
                image_data = bild.read()

                # we check the mime type, bcs we only want to accept certain file types
                mimetype = bild.mimetype

                if not mimetype in ['image/jpeg', 'image/png', 'image/gif', 'image/svg+xml', 'image/webp', 'image/bmp']:
                    flash("Nicht unterstütztes Bildformat", category="error")
                    return redirect(url_for('auth.registerRestaurant'))


                new_image = Image(data=image_data, name=bild.filename, mimetype=bild.mimetype)
                db.session.add(new_image)
                db.session.commit()
                image_id = new_image.id # ID of the newly saved image
            else:
                image_id = None
                

            new_restaurant = Restaurant(
                    restaurantName=restaurantName, beschreibung=beschreibung, straße=straße, 
                    hausnummer=hausnummer, plz=plz, email=email, passwort=passwort, image_id=image_id, flag = "Restaurant")
            
            db.session.add(new_restaurant)
            db.session.commit()
            öffnungszeit1 = Oeffnungszeit(tag='Montag', restaurant_uid=new_restaurant.uid)
            öffnungszeit2 = Oeffnungszeit(tag='Dienstag', restaurant_uid=new_restaurant.uid)
            öffnungszeit3 = Oeffnungszeit(tag='Mittwoch', restaurant_uid=new_restaurant.uid)
            öffnungszeit4 = Oeffnungszeit(tag='Donnerstag', restaurant_uid=new_restaurant.uid)
            öffnungszeit5 = Oeffnungszeit(tag='Freitag', restaurant_uid=new_restaurant.uid)
            öffnungszeit6 = Oeffnungszeit(tag='Samstag', restaurant_uid=new_restaurant.uid)
            öffnungszeit7 = Oeffnungszeit(tag='Sonntag', restaurant_uid=new_restaurant.uid)
            db.session.add_all([öffnungszeit1,öffnungszeit2,öffnungszeit3,öffnungszeit4,öffnungszeit5,öffnungszeit6,öffnungszeit7])
            db.session.commit()
            new_user = User.query.filter_by(email=email).first()
            login_user(new_user, remember=True)
            flash('Geschäftsaccount wurde erfolgreich erstellt!', category='success')
            return redirect(url_for('views.homeRestaurant'))
        else:
            flash("Wenn Sie ein Bild hochladen wollen, laden Sie es bitte noch einmal hoch", category="error")
        
    
    return render_template("registerRestaurant.html",restaurant=current_user, form_data=form_data)
