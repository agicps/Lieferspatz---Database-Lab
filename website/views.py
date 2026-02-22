from flask import Blueprint, Response, render_template
from flask_login import login_required, current_user, login_user
from sqlalchemy import or_, and_, case, literal,delete
from  . import db
from .models import Restaurant, Lieferradius, Oeffnungszeit, Item, Kategorie, User, Customer, CartItem, Order, OrderItem, OrderStatus, Notification, StatusChanged, Image
from flask import Blueprint, current_app, render_template, request, flash, redirect, url_for
import datetime
from datetime import time
from flask import request, jsonify, session
import os
from werkzeug.utils import secure_filename


views = Blueprint('views', __name__)

@views.route('/')
@login_required
def home():
    # flash("uid: " + str(current_user.uid))
    today = datetime.datetime.today()
    weekday = ""
    now = datetime.datetime.now()
    stringTime = now.strftime('%H:%M:%S')
    timeFormat = '%H:%M:%S'
    timeTime = datetime.datetime.strptime(stringTime, timeFormat).time()
    """ print(timeTime)
    print(stringTime)
    print(now) """

    if today.weekday() == 0:
        weekday = "Montag"
    if today.weekday() == 1:
        weekday = "Dienstag"
    if today.weekday() == 2:
        weekday = "Mittwoch"
    if today.weekday() == 3:
        weekday = "Donnerstag"
    if today.weekday() == 4:
        weekday = "Freitag"
    if today.weekday() == 5:
        weekday = "Samstag"
    if today.weekday() == 6:
        weekday = "Sonntag"

    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = 0
    for cartItem in cartItems:
        anzahl += cartItem.quantity
    statusChange = StatusChanged.query.filter_by(customer_uid=current_user.uid).all()
    
    restaurantsRadiusOffen1 = db.session.query(
        Restaurant.rid,Restaurant.uid,Restaurant.restaurantName, Restaurant.beschreibung,
        Restaurant.image_id, Oeffnungszeit.start1, Oeffnungszeit.ende1, Oeffnungszeit.start2, Oeffnungszeit.ende2, Oeffnungszeit.flag1, Oeffnungszeit.flag2
        ).join(Lieferradius).join(Oeffnungszeit).join(Image
        ).filter(Restaurant.uid==Lieferradius.restaurant_uid, Restaurant.uid == Oeffnungszeit.restaurant_uid, 
        Lieferradius.plz == current_user.plz, Oeffnungszeit.tag==weekday, Image.id == Restaurant.image_id 
        ).filter(or_(and_(Oeffnungszeit.start1 < timeTime, Oeffnungszeit.ende1 > timeTime),and_(Oeffnungszeit.start2 < timeTime, Oeffnungszeit.ende2 > timeTime))).all()

    restaurantsRadiusOffen2 = db.session.query(
        Restaurant.rid,Restaurant.uid,Restaurant.restaurantName, Restaurant.beschreibung,
        Restaurant.image_id, Oeffnungszeit.start1, Oeffnungszeit.ende1, Oeffnungszeit.start2, Oeffnungszeit.ende2, Oeffnungszeit.flag1, Oeffnungszeit.flag2
        ).join(Lieferradius).join(Oeffnungszeit).filter(Restaurant.uid==Lieferradius.restaurant_uid, Restaurant.uid == Oeffnungszeit.restaurant_uid, 
        Lieferradius.plz == current_user.plz, Oeffnungszeit.tag==weekday, Restaurant.image_id == None
        ).filter(or_(and_(Oeffnungszeit.start1 < timeTime, Oeffnungszeit.ende1 > timeTime),and_(Oeffnungszeit.start2 < timeTime, Oeffnungszeit.ende2 > timeTime))).all()
    
    restaurantsRadiusOffen = restaurantsRadiusOffen1 + restaurantsRadiusOffen2

    restaurantsRadiusOffen.sort()
    

    #restaurantsRadiusOffen = db.session.query(restaurantsLieferradius).join(Öffnungszeit).filter(restaurantsLieferradius.id==Öffnungszeit.restaurant_id, Öffnungszeit.tag==datetime.datetime.today()).all()
    """
    oeffnungszeitenOffen = []
    for öffnungszeit in öffnungszeiten:
        if (öffnungszeit.start1 < datetime.datetime.now() and datetime.datetime.now() < öffnungszeit.ende1) or (öffnungszeit.start2 < datetime.datetime.now() and datetime.datetime.now() < öffnungszeit.ende2):
            oeffnungszeitenOffen.append(öffnungszeit)
        """

    return render_template("home.html", user=current_user, restaurantsRadiusOffen=restaurantsRadiusOffen, jetzt = timeTime, anzahl = anzahl, statusChange=statusChange) #aktuellen Nutzer referenzieren, ist er eingeloggt?

@views.route('/homeRestaurant')
@login_required
def homeRestaurant():
    restaurants = Restaurant.query.all()
    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")
        
   
    # filterby lieferradius enthält current_user.plz
    return render_template("homeRestaurant.html", restaurant=current_user, restaurants=restaurants, anzahl=anzahl) #aktuellen Nutzer referenzieren, ist er eingeloggt?


@views.route('/bestellSeite', methods = ['GET', 'POST'])
@login_required
def bestellSeite():
    uid = request.form.get('uid') if request.method == 'POST' else request.args.get('uid')

    selected_restaurant = Restaurant.query.get(uid)

    # check Oeffnungszeit
    wochentag = datetime.datetime.today().weekday()
    weekday = ""
    print(wochentag)
    if(wochentag == 0):
        weekday = "Montag"
    elif(wochentag == 1):
        weekday = "Dienstag"
    elif(wochentag == 2):
        weekday = "Mittwoch"
    elif(wochentag == 3):
        weekday = "Donnerstag"
    elif(wochentag == 4):
        weekday = "Freitag"
    elif(wochentag == 5):
        weekday = "Samstag"
    else:
        weekday = "Sonntag"

    now = datetime.datetime.now()
    stringTime = now.strftime('%H:%M:%S')
    timeFormat = '%H:%M:%S'
    timeTime = datetime.datetime.strptime(stringTime, timeFormat).time()

    # check if the restaurant is open:
    restaurantIsOpen = db.session.query(
        Restaurant.uid, Restaurant.restaurantName, Oeffnungszeit.id, Oeffnungszeit.tag, 
        Oeffnungszeit.restaurant_uid, Oeffnungszeit.start1, Oeffnungszeit.ende1, Oeffnungszeit.start2, Oeffnungszeit.ende2
        ).join(Oeffnungszeit
        ).filter(Restaurant.uid==selected_restaurant.uid, Restaurant.uid==Oeffnungszeit.restaurant_uid, Oeffnungszeit.tag==weekday
        ).filter(or_(and_(Oeffnungszeit.start1 < timeTime, Oeffnungszeit.ende1 > timeTime
        ),and_(Oeffnungszeit.start2 < timeTime, Oeffnungszeit.ende2 > timeTime))).first()

    if(not restaurantIsOpen):
        flash(selected_restaurant.restaurantName + " ist momentan geschlossen", category="error")


    if selected_restaurant is None:
        flash('Restaurant not found ' + "uid = " + str(uid), category='error')
        return redirect(url_for('views.home'))

    kategorien = Kategorie.query.filter_by(restaurant_uid=selected_restaurant.uid).all()
    sel_cat = request.form.get('category', 'Alles')

    if sel_cat == 'Alles':
        items = Item.query.filter_by(restaurant_uid=selected_restaurant.uid).join(Kategorie).filter(Kategorie.kategorie==Item.kategorie_kategorie, Kategorie.restaurant_uid==selected_restaurant.uid).order_by(Kategorie.id).all()
    else:
        items = Item.query.filter_by(restaurant_uid=selected_restaurant.uid, kategorie_kategorie=sel_cat).all()

    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = 0
    for cartItem in cartItems:
        anzahl += cartItem.quantity

    return render_template("bestellSeite.html", user=current_user, kategorien=kategorien, selected_restaurant=selected_restaurant, items=items, sel_cat=sel_cat, anzahl=anzahl)
    
    
    
@views.route('/add_to_cart', methods=['POST'])
@login_required
def add_to_cart():
    # uid of the customer that is currently using the page
    c_uid = request.form.get('c_uid')
    # uid of the restaurant
    r_uid = request.form.get('r_uid')
    # uid of the item
    i_id = request.form.get('i_id')
    cI_quantity = request.form.get('quantity')
    # converting the quantity to an integer ()
    cI_quantity = int(cI_quantity) if cI_quantity else 0

    sel_cat = request.form.get('kategorie', 'Alles')


    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = cI_quantity
    for cartItem in cartItems:
        anzahl += cartItem.quantity

    kategorien = Kategorie.query.filter_by(restaurant_uid=r_uid).all()

    selected_restaurant = Restaurant.query.get(r_uid)

    # query first cart item to check if the cart is empty
    first_cart_item = CartItem.query.filter_by(customer_uid=c_uid).first()

    # checking if the cart is not empty
    if first_cart_item is not None:
        # if the Cart is not empty we have to check if the restaurant UID matches to the items of the current cart
        #flash('first_cart_item.restaurant_uid: '+ str(first_cart_item.restaurant_uid))
        #flash('r_uid: ' + str(r_uid))
        if int(first_cart_item.restaurant_uid) != int(r_uid):
            flash('Sie können nicht Gerichte von verschiedenen Restaurants in den Warenkorb tun!', category="error")
            flash('Leeren sie den Warenkorb oder schließen sie die aktuelle Bestellung ab, wenn sie bei diesem Restaurant einkaufen wollen!', category="error")
            return redirect(url_for('views.bestellSeite', uid=r_uid))
    
    item = Item.query.get(i_id)
    
    # if the cart is empty and the UID match, we proceed to add the item
    # common Add/Update Logic
        
    cart_item = CartItem.query.filter_by(customer_uid=c_uid, item_id=i_id).first()
    selected_Item = Item.query.filter_by(id=i_id).first()
    # checking if this item exists in the cart of this customer (item is associated to restaurant's id)

    if selected_Item:
        total = cI_quantity * selected_Item.preis

        if not cart_item:
            db.session.add(CartItem(customer_uid=c_uid, restaurant_uid=r_uid, item_id=i_id, quantity=cI_quantity, total_price=total, item_name=item.name, item_beschreibung=item.beschreibung, image_id=item.image_id, item_preis=item.preis))
        else:
            # the item already exists in the cart -> we'll update the according CartItem row
            # we just adjust the total quantity and total price
            temp_quantity = cart_item.quantity + cI_quantity
            cart_item.quantity = temp_quantity
            cart_item.total_price = float(temp_quantity) * float(selected_Item.preis)
                
        db.session.commit()
        flash("Gericht wurde in den Warenkorb gelegt!")
        if sel_cat == 'Alles':
            items = Item.query.filter_by(restaurant_uid=selected_restaurant.uid).join(Kategorie).filter(Kategorie.kategorie==Item.kategorie_kategorie, Kategorie.restaurant_uid==selected_restaurant.uid).order_by(Kategorie.id).all()

        else:
            items = Item.query.filter_by(restaurant_uid=r_uid, kategorie_kategorie=sel_cat).all()

        return render_template("bestellSeite.html", user=current_user, kategorien=kategorien, selected_restaurant=selected_restaurant, items=items, sel_cat=sel_cat,anzahl=anzahl)
    else:
            # Handle the case where the item is not found
            flash('Das Gericht existiert nicht mehr!', category='error')

    return render_template("bestellseite.html",user=current_user, anzahl=anzahl)

@views.route('/shoppingCart')
@login_required
def shoppingCart():
    
    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).join(Item, CartItem.item_id == Item.id).all()
    current_customer = Customer.query.filter_by(uid=current_user.uid).first() 
    print(current_customer)
    customer_name = current_customer.vorname + " " + current_customer.nachname
    # flash("customer uid: " + str(cartItems[0].customer_uid))

    # Now, each CartItem in items has an associated item, which can be accessed via cartItem.item
    # For example, to get the name of the item of the first cartItem:
    # item_name = cartItems[0].item.name if cartItems else None

    # Initialize total sum
    total_sum = 0.0

    # Iterate over each cart item and add its total_price to the total sum
    for item in cartItems:
        total_sum += item.total_price

    total_sum=round(total_sum,2)

    
    if cartItems:
        # Get the restaurant UID from the first cart item
        r_uid = cartItems[0].restaurant_uid
        # Query the Restaurant model to get the restaurant details
        selected_restaurant = Restaurant.query.filter_by(uid=r_uid).first()
        # Now 'selected_restaurant' holds the Restaurant object of the current restaurant

        # we check if the Restaurant is open, if  not we want to notify the user that it's closed
        wochentag = datetime.datetime.today().weekday()
        weekday = ""
        print(wochentag)
        if(wochentag == 0):
            weekday = "Montag"
        elif(wochentag == 1):
            weekday = "Dienstag"
        elif(wochentag == 2):
            weekday = "Mittwoch"
        elif(wochentag == 3):
            weekday = "Donnerstag"
        elif(wochentag == 4):
            weekday = "Freitag"
        elif(wochentag == 5):
            weekday = "Samstag"
        else:
            weekday = "Sonntag"

        now = datetime.datetime.now()
        stringTime = now.strftime('%H:%M:%S')
        timeFormat = '%H:%M:%S'
        timeTime = datetime.datetime.strptime(stringTime, timeFormat).time()

        # check if the restaurant is open:
        restaurantIsOpen = db.session.query(
            Restaurant.uid, Restaurant.restaurantName, Oeffnungszeit.id, Oeffnungszeit.tag, 
            Oeffnungszeit.restaurant_uid, Oeffnungszeit.start1, Oeffnungszeit.ende1, Oeffnungszeit.start2, Oeffnungszeit.ende2
            ).join(Oeffnungszeit
            ).filter(Restaurant.uid==selected_restaurant.uid, Restaurant.uid==Oeffnungszeit.restaurant_uid, Oeffnungszeit.tag==weekday
            ).filter(or_(and_(Oeffnungszeit.start1 < timeTime, Oeffnungszeit.ende1 > timeTime
            ),and_(Oeffnungszeit.start2 < timeTime, Oeffnungszeit.ende2 > timeTime))).first()

        if(not restaurantIsOpen):
            flash(selected_restaurant.restaurantName + " ist momentan geschlossen", category="error")

    else: 
        selected_restaurant = None
    
    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = 0
    for cartItem in cartItems:
        anzahl += cartItem.quantity

    statusChange = StatusChanged.query.filter_by(customer_uid=current_user.uid).all()


    	
    return render_template("shoppingCart.html",items=items, selected_restaurant=selected_restaurant, cartItems=cartItems, user=current_user, sum=total_sum, customer_name=customer_name, anzahl=anzahl, statusChange=statusChange) #aktuellen Nutzer referenzieren, ist er eingeloggt?

@views.route('/update_cart_item', methods=['POST'])
@login_required
def update_cart_item():
    # cart item id
    cI_id = request.form.get('cI_id') 

    # Retrieve the quantity using the dynamic key
    new_quantity = request.form.get(f'quant[{cI_id}]')  
    # flash(str(new_quantity)) # test

    cart_item = CartItem.query.get(cI_id) # fetch cart item from the database

    i_id = cart_item.item_id

    # fetching the associated item from the database
    item = Item.query.get(i_id)

    price = item.preis
    new_total = float(price) * float(new_quantity)

    if cart_item: # if the cart item exists
        # update the attributes
        cart_item.quantity = new_quantity
        cart_item.total_price = new_total
        db.session.commit()
        flash("Die Menge wurde erfolgreich aktualisiert!", category="success")
    else:
        flash("Dieses Gericht wurde im Warenkorb nicht gefunden!", category="error")
        

    return redirect(url_for('views.shoppingCart'))


@views.route('/delete_cart_item', methods=['POST'])
@login_required 
def delete_cart_item():
    # Cart Item ID
    cI_id = request.form.get('cI_id')
    # cI with this ID
    cI = CartItem.query.filter_by(id=cI_id).first()
    # check if the cartItem exists, if yes delete it
    if cI:
        db.session.delete(cI)
        db.session.commit()
        flash("Dieses Gericht wurde erfolgreich aus dem Warenkorb entfernt!",category="success")
    else:
        # If the cart item does not exist
        flash("Cart item not found.", "error")


    return redirect(url_for('views.shoppingCart'))

# return render_template("shoppingCart.html",user=current_user)


# deleting all items in the cart
@views.route('/delete_cart', methods=['POST'])
@login_required 
def delete_cart():
    # id of current user
    c_id = current_user.uid

    # fetch cart Items associated with the customer
    cart_items = CartItem.query.filter_by(customer_uid = c_id).all()

    # delete all cart items
    CartItem.query.filter_by(customer_uid=c_id).delete()
    
    # commit the changes
    db.session.commit()

    flash("Alle Gerichte wurden aus dem Warenkorb entfernt!", category="success")
    return redirect(url_for('views.shoppingCart'))

@views.route('/place_order', methods=['POST'])
@login_required 
def place_order():

    u_id = current_user.uid

    r_uid = request.form.get('uid')

    extraWish = request.form.get('wishes')

    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).join(Item, CartItem.item_id == Item.id).all()

    # Initialize total sum
    total_sum = 0.0

    # Iterate over each cart item and add its total_price to the total sum
    for item in cartItems:
        total_sum += item.total_price
    
    total_sum = round(total_sum,2)

    if (len(cartItems) == 0):
        flash("Es ist ein Fehler aufgetreten!", category="error")
        return redirect(url_for('views.shoppingCart'))
        
        
    # Query the Restaurant model to get the restaurant details
    selected_restaurant = Restaurant.query.filter_by(uid=r_uid).first()
    # Now 'selected_restaurant' holds the Restaurant object of the current restaurant
    
    wochentag = datetime.datetime.today().weekday()
    weekday = ""
    print(wochentag)
    if(wochentag == 0):
        weekday = "Montag"
    elif(wochentag == 1):
        weekday = "Dienstag"
    elif(wochentag == 2):
        weekday = "Mittwoch"
    elif(wochentag == 3):
        weekday = "Donnerstag"
    elif(wochentag == 4):
        weekday = "Freitag"
    elif(wochentag == 5):
        weekday = "Samstag"
    else:
        weekday = "Sonntag"

    now = datetime.datetime.now()
    stringTime = now.strftime('%H:%M:%S')
    timeFormat = '%H:%M:%S'
    timeTime = datetime.datetime.strptime(stringTime, timeFormat).time()

    # check if the restaurant is open:
    restaurantIsOpen = db.session.query(
        Restaurant.uid, Restaurant.restaurantName, Oeffnungszeit.id, Oeffnungszeit.tag, 
        Oeffnungszeit.restaurant_uid, Oeffnungszeit.start1, Oeffnungszeit.ende1, Oeffnungszeit.start2, Oeffnungszeit.ende2
        ).join(Oeffnungszeit
        ).filter(Restaurant.uid==selected_restaurant.uid, Restaurant.uid==Oeffnungszeit.restaurant_uid, Oeffnungszeit.tag==weekday
        ).filter(or_(and_(Oeffnungszeit.start1 < timeTime, Oeffnungszeit.ende1 > timeTime
        ),and_(Oeffnungszeit.start2 < timeTime, Oeffnungszeit.ende2 > timeTime))).first()

    if(not restaurantIsOpen):
        flash("Bestellen Sie bitte wenn das Restaurant geöffnet ist.", category="error")
        return render_template("shoppingCart.html",user=current_user, order_placed=False)
    elif (len(cartItems) == 0):
        flash("Es ist ein Fehler aufgetreten", category="error")
        return render_template("shoppingCart.html",user=current_user, order_placed=False)
    else:
        new_order = Order(customer_uid=current_user.uid, restaurant_uid=r_uid, extra_wish=extraWish, total=total_sum, creationDate=datetime.datetime.now() )
        new_notification = Notification(restaurant_uid=r_uid)
        db.session.add_all([new_order, new_notification])
        db.session.commit()

        # copying CartItem details to OrderItem
        for cartItem in cartItems:
            
            # if cartItem has an image_id, then we clone the associated image and assign this id to the new_order_item
            # Step 1: Fetch the existing image
            original_image = Image.query.get(cartItem.image_id)

            if original_image:
                # Step 2: Create a new Image object with the same data
                cloned_image = Image(data=original_image.data, 
                         name=original_image.name, 
                         mimetype=original_image.mimetype)
                
                 # Step 3: Add the new object to the session and commit
                db.session.add(cloned_image)
                db.session.commit()

                # Step 4: Assign the id of the cloned image to the order_item
                new_order_item = OrderItem(order_id=new_order.id, item_id=cartItem.item_id, item_name=cartItem.item.name,item_beschreibung= cartItem.item.beschreibung, item_menge=cartItem.quantity, item_preis=cartItem.item.preis, image_id=cloned_image.id)
                db.session.add(new_order_item)
                db.session.commit() 
            else: 
                new_order_item = OrderItem(order_id=new_order.id, item_id=cartItem.item_id, item_name=cartItem.item.name,item_beschreibung= cartItem.item.beschreibung, item_menge=cartItem.quantity, item_preis=cartItem.item.preis)
                db.session.add(new_order_item)
                db.session.commit() 

        # deleting all CartItem objects that are referenced by the user
        CartItem.query.filter_by(customer_uid=u_id).delete()
        db.session.commit()

        flash("Bestellung ist eingegangen", category="success")
        return render_template("shoppingCart.html",user=current_user, order_placed=True, selected_restaurant=selected_restaurant)


@views.route('/orderHistory', methods=['GET', 'POST'])
# make sure you order them according to the requirements
@login_required
def orderHistory():


    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Restaurant.restaurantName
    ).join(
        Restaurant, 
        Restaurant.uid == Order.restaurant_uid
    ).filter(
        Restaurant.uid == Order.restaurant_uid,
        Order.customer_uid == current_user.uid
    ).order_by(
    case(
        (Order.status == OrderStatus.IN_BEARBEITUNG, 1),
        (Order.status == OrderStatus.IN_ZUBEREITUNG, 2),
        (Order.status == OrderStatus.ABGESCHLOSSEN, 3),
        (Order.status == OrderStatus.STORNIERT, 4),
        else_=5
    ),
        Order.creationDate.desc()
    ).all()


    selected_order_items = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        OrderItem.order_id, 
        OrderItem.item_id, 
        OrderItem.item_name, 
        OrderItem.item_beschreibung, 
        OrderItem.item_menge,
        OrderItem.item_preis,
        OrderItem.image_id

    ).join(OrderItem,
        Order.id == OrderItem.order_id
    ).filter(
        OrderItem.order_id == Order.id,
        Order.customer_uid == current_user.uid
    ).all()

    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = 0
    for cartItem in cartItems:
        anzahl += cartItem.quantity

    new_status = StatusChanged.query.filter_by(customer_uid=current_user.uid)
    for status in new_status:
        db.session.delete(status)

    db.session.commit()

    return render_template("orderHistory.html", user=current_user, selected_orders=selected_orders, selected_order_items=selected_order_items, anzahl=anzahl) #aktuellen Nutzer referenzieren, ist er eingeloggt?

@views.route('/orderHistoryRestaurant')
@login_required
def orderHistoryRestaurant():

    restaurant = Restaurant.query.get(current_user.uid)

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname,
        Customer.straße,
        Customer.hausnummer,
        Customer.plz
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid
    ).order_by(
    case(
        (Order.status == OrderStatus.IN_BEARBEITUNG, 1),
        (Order.status == OrderStatus.IN_ZUBEREITUNG, 2),
        (Order.status == OrderStatus.ABGESCHLOSSEN, 3),
        (Order.status == OrderStatus.STORNIERT, 4),
        else_=5
    ),
        Order.creationDate.desc()
    ).all()

    selected_order_items = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        OrderItem.order_id, 
        OrderItem.item_id, 
        OrderItem.item_name, 
        OrderItem.item_beschreibung, 
        OrderItem.item_menge,
        OrderItem.item_preis,
        OrderItem.image_id
    ).join(OrderItem,
        Order.id == OrderItem.order_id
    ).filter(
        OrderItem.order_id == Order.id,
        Order.restaurant_uid == current_user.uid
    ).all()

    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")



    return render_template("orderHistoryRestaurant.html", restaurant=restaurant, selected_orders=selected_orders, selected_order_items=selected_order_items, anzahl=anzahl) #aktuellen Nutzer referenzieren, ist er eingeloggt?

@views.route('/inBearbeitung', methods = ['GET', 'POST'])
@login_required
def inBearbeitung():

    restaurant = Restaurant.query.get(current_user.uid)

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname,
        Customer.straße,
        Customer.hausnummer,
        Customer.plz
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid,
        Order.status == OrderStatus.IN_BEARBEITUNG
    ).order_by(Order.creationDate.desc()
    ).all()

    selected_order_items = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        OrderItem.order_id, 
        OrderItem.item_id, 
        OrderItem.item_name, 
        OrderItem.item_beschreibung, 
        OrderItem.item_menge,
        OrderItem.item_preis,
        OrderItem.image_id
    ).join(OrderItem,
        Order.id == OrderItem.order_id
    ).filter(
        OrderItem.order_id == Order.id,
        Order.status == OrderStatus.IN_BEARBEITUNG,
        Order.restaurant_uid == current_user.uid
    ).all()

    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
     

    for notification in notifications:
        db.session.delete(notification)
    
    db.session.commit()

    return render_template("inBearbeitung.html", restaurant=restaurant, selected_orders=selected_orders, selected_order_items=selected_order_items)

@views.route('/acceptOrder', methods = ['GET', 'POST'])
@login_required
def acceptOrder():
    oid = request.form.get('oid')
    selected_order = Order.query.get(oid)
    selected_order.status = OrderStatus.IN_ZUBEREITUNG
    new_status = StatusChanged(customer_uid=selected_order.customer_uid)
    db.session.add(new_status)
    db.session.commit()

    # we want to get the updated list so we can render it
    # otherwise the table will be empty before reloading the page

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid,
        Order.status == OrderStatus.IN_BEARBEITUNG
    ).all()


    flash("Bestellung wurde akzeptiert und wird jetzt zubereitet",category="success")

    return render_template("/inBearbeitung.html", restaurant=current_user, selected_orders=selected_orders)

@views.route('/declineOrder', methods = ['GET', 'POST'])
@login_required
def declineOrder():
    oid = request.form.get('oid')
    selected_order = Order.query.get(oid)
    selected_order.status = OrderStatus.STORNIERT
    new_status = StatusChanged(customer_uid=selected_order.customer_uid)
    db.session.add(new_status)
    db.session.commit()

    # we want to get the updated list so we can render it
    # otherwise the table will be empty before reloading the page

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid,
        Order.status == OrderStatus.IN_BEARBEITUNG
    ).all()

    flash("Bestellung wurde storniert", category="error")

    return render_template("/inBearbeitung.html", restaurant=current_user, selected_orders=selected_orders)

@views.route('/finishOrder', methods = ['GET', 'POST'])
@login_required
def finishOrder():
    oid = request.form.get('oid')
    selected_order = Order.query.get(oid)
    selected_order.status = OrderStatus.ABGESCHLOSSEN
    new_status = StatusChanged(customer_uid=selected_order.customer_uid)
    db.session.add(new_status)
    db.session.commit()

    # we want to get the updated list so we can render it
    # otherwise the table will be empty before reloading the page

    restaurant = Restaurant.query.get(current_user.uid)

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid,
        Order.status == OrderStatus.IN_ZUBEREITUNG
    ).all()

    flash("Bestellung wurde fertiggestellt", category="success")

    return render_template("/inZubereitung.html", restaurant=restaurant, selected_orders=selected_orders)

@views.route('/inZubereitung', methods = ['GET', 'POST'])
@login_required
def inZubereitung():

    restaurant = Restaurant.query.get(current_user.uid)

    selected_orders = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        Customer.vorname,
        Customer.nachname,
        Customer.straße,
        Customer.hausnummer,
        Customer.plz
    ).join(
        Customer, 
        Customer.uid == Order.customer_uid
    ).filter(
        Customer.uid == Order.customer_uid,
        Order.restaurant_uid == current_user.uid,
        Order.status == OrderStatus.IN_ZUBEREITUNG
    ).order_by(Order.creationDate.desc()
    ).all()

    selected_order_items = db.session.query(
        Order.id, 
        Order.customer_uid, 
        Order.restaurant_uid, 
        Order.extra_wish, 
        Order.total, 
        Order.creationDate, 
        Order.status, 
        OrderItem.order_id, 
        OrderItem.item_id, 
        OrderItem.item_name, 
        OrderItem.item_beschreibung, 
        OrderItem.item_menge,
        OrderItem.item_preis,
        OrderItem.image_id
    ).join(OrderItem,
        Order.id == OrderItem.order_id
    ).filter(
        OrderItem.order_id == Order.id,
        Order.status == OrderStatus.IN_ZUBEREITUNG,
        Order.restaurant_uid == current_user.uid
    ).all()

    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")

    return render_template("inZubereitung.html", restaurant=restaurant, selected_orders=selected_orders, selected_order_items=selected_order_items, anzahl=anzahl)

@views.route('/settingsUser', methods = ['GET','POST'])
@login_required
def settingsUser():
    customer = Customer.query.get(current_user.uid)

    cartItems = CartItem.query.filter_by(customer_uid=current_user.uid).all()
    anzahl = 0
    for cartItem in cartItems:
        anzahl += cartItem.quantity

    statusChange = StatusChanged.query.filter_by(customer_uid=current_user.uid).all()


    if request.method =='POST':
        data = Customer.query.get(request.form.get('id'))

        straße = request.form['straße']
        hausnummer = request.form ['hausnummer']
        plz = request.form['plz']


        if plz:
            plz = int(plz)
            if data.straße == straße and data.hausnummer == hausnummer and data.plz == plz:
                flash('Es wurde keine Änderung der Daten vorgenommen!', category='error')  
                return redirect(url_for('views.settingsUser'))
        
        if len(straße) < 2:
            flash('Straße muss mindestens 2 Zeichen haben.', category='error')
        elif len(hausnummer) < 1:
            flash('Hausnummer muss mindestens 1 Zeichen haben.', category='error')
        elif len(str(plz)) != 5:
            flash('Postleitzahl muss genau 5 Zeichen haben.', category='error')
        elif int(plz) <= 0:
            flash('Geben Sie eine gültige Postleitzahl ein!', category='error')  

        else: 
            data.straße = straße
            data.hausnummer = hausnummer
            data.plz=int(plz)
            db.session.commit()
            flash("Die Daten wurden erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.settingsUser'))

    return render_template("settingsUser.html", user=customer, anzahl=anzahl, statusChange=statusChange)

@views.route('/settingsRestaurant', methods = ['GET','POST'])
@login_required
def settingsRestaurant():

    restaurant = Restaurant.query.get(current_user.uid)
    if restaurant.image_id:
        restaurantImage = Image.query.filter_by(id=restaurant.image_id).first()
    else:
        restaurantImage = None

    if request.method =='GET':
        notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
        anzahl = len(notifications)
        if anzahl == 1:
            flash("Sie haben 1 neue Bestellung!", category="success")
        if anzahl > 1:
                flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")


    if request.method =='POST':
        data = Restaurant.query.get(request.form.get('id'))
        beschreibung = request.form.get('beschreibung')
        straße = request.form.get('straße')
        hausnummer = request.form.get('hausnummer')
        plz = request.form.get('plz')
        bild = request.files.get('bild')


        # Check if a file was uploaded
        new_image_uploaded = bild and bild.filename != ''


        if plz:
            plz = int(plz)
            if (data.beschreibung== beschreibung and 
                data.straße == straße and 
                data.hausnummer == hausnummer and 
                data.plz == plz and 
                not new_image_uploaded):
                flash('Es wurde keine Änderung der Daten vorgenommen!', category='error')  
                return redirect(url_for('views.settingsRestaurant'))
        
        # validations
        if len(beschreibung) < 2:
            flash('Beschreibung muss mindestens 2 Zeichen haben.', category='error')
        elif len(straße) < 2:
            flash('Straße muss mindestens 2 Zeichen haben.', category='error')
        elif len(hausnummer) < 1:
            flash('Hausnummer muss mindestens 1 Zeichen haben.', category='error')
        elif len(str(plz)) != 5:
            flash('Postleitzahl muss genau 5 Zeichen haben.', category='error')
        elif int(plz) <= 0:
            flash('Geben Sie eine gültige Postleitzahl ein!', category='error') 
        else:
            if new_image_uploaded:

                # process the new image
                image_data = bild.read()

                # we check the mime type, bcs we only want to accept certain file types
                mimetype = bild.mimetype

                if not mimetype in ['image/jpeg', 'image/png', 'image/gif', 'image/svg+xml', 'image/webp', 'image/bmp']:
                    flash("Nicht unterstütztes Bildformat", category="error")
                    return redirect(url_for('views.settingsRestaurant'))

                # delete current image
                current_image = Image.query.filter_by(id = restaurant.image_id).first()

                if current_image:
                    db.session.delete(current_image)
                    db.session.commit()  # Commit the deletion
                    restaurant.image_id = None  # Reset the user's image_id to None for data integrity


                new_image = Image(data=image_data, name=bild.filename, mimetype=bild.mimetype)
                db.session.add(new_image)
                db.session.commit()
                restaurant.image_id = new_image.id # update foreign key

            # update restaurant data
            data.beschreibung = beschreibung
            data.straße = straße
            data.hausnummer = hausnummer
            data.plz = int(plz)
            db.session.commit()
            flash("Die Daten wurden erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.settingsRestaurant'))
        
    return render_template("settingsRestaurant.html", restaurant=restaurant, restaurantImage=restaurantImage)

@views.route('/deliveryRadius', methods = ['GET', 'POST'])
@login_required
def deliveryRadius():
    restaurant = Restaurant.query.get(current_user.uid)
    data = Lieferradius.query.filter_by(restaurant_uid=current_user.uid)

    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")

    return render_template("deliveryRadius.html", restaurant=restaurant, postleitzahlen=data, anzahl=anzahl) #aktuellen Nutzer referenzieren, ist er eingeloggt?

@views.route('/items', methods = ['GET', 'POST'])
@login_required
def items():
    restaurant = Restaurant.query.get(current_user.uid)
    kategorien = Kategorie.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahlKategorien = len(kategorien) + 1
    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")
                
    # left join so we also include items without an image or category
    items = db.session.query(
    Item.id, Item.name, Item.beschreibung, Item.image_id, Item.preis,
    Item.kategorie_kategorie, Image.name.label('image_name'), Kategorie.id.label('kategorie_id')
    ).outerjoin(Image, Image.id == Item.image_id
    ).outerjoin(Kategorie, Kategorie.kategorie == Item.kategorie_kategorie
    ).filter(Item.restaurant_uid == current_user.uid, Kategorie.restaurant_uid == current_user.uid).all()

    print(items)
    
    # items without a category
    items_without_kategorie = [item for item in items if not item.kategorie_kategorie]

    #print(items_without_kategorie)


    # items with a category, sorted by their id
    items_with_kategorie = [item for item in items if item.kategorie_kategorie]

    # print(items_with_kategorie)

    # Sort items by the category ID
    # Sort items without kategorie first, and then sort items with kategorie by kategorie.id
    sorted_items = sorted(items_without_kategorie, key=lambda x: x[0]) + sorted(items_with_kategorie, key=lambda x: (x[-1] is not None, x[-1]))

    print(sorted_items)

    return render_template("items.html", restaurant=restaurant, items=sorted_items, kategorien = kategorien,
                            anzahlKategorien=anzahlKategorien, anzahl=anzahl, )



@views.route('/openingHours', methods = ['GET', 'POST'])
@login_required
def openingHours():
    restaurant = Restaurant.query.get(current_user.uid)
    data = Oeffnungszeit.query.filter_by(restaurant_uid=current_user.uid)
    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")
    return render_template("openingHours.html", restaurant=restaurant, öffnungszeiten=data, anzahl=anzahl)

"""
@views.route('/insertKategoryAbove', methods = ['POST'])
@login_required
def insertKategoryAbove():
    if request.method =='POST':
        data = Kategorie.query.get(request.form.get('id'))
        #new_data=Kategorie(id=data.id + 1, kategorie=data.kategorie, restaurant_uid=current_user.uid)
        kategorie = request.form['kategorie']

        kategorien = Kategorie.query.filter_by(kategorie=kategorie, restaurant_uid=current_user.uid).all()
        if kategorien:
            flash('Die eingegebene Kategorie existiert in Ihrem Menü bereits!', category = 'error')
            return redirect(url_for('views.items'))

        else: 
            with db.session.begin():
                kategorienPlus = Kategorie.query.filter_by(restaurant_uid=current_user.uid).all()
                for kategoriePlus in kategorienPlus:
                    if kategoriePlus.id >= data.id:
                        kategoriePlus.id+=1  
                db.session.commit()  
            new_kategorie=Kategorie(id = data.id, kategorie=kategorie, restaurant_uid=current_user.uid)
            db.session.add(new_kategorie)
            db.session.commit()
            flash('Die eingegebene Kategorie wurde erfolgreich zum Menü hinzugefügt!' , category='success')
            return redirect(url_for('views.items'))
    
    return render_template("items.html",restaurant=current_user)
"""

@views.route('/insertKategory', methods = ['POST'])
@login_required
def insertKategory():
    if request.method =='POST':
        kategorie = request.form['kategorie']

        kategorien = Kategorie.query.filter_by(kategorie=kategorie, restaurant_uid=current_user.uid).first()
        if kategorien:
            flash('Die eingegebene Kategorie existiert in Ihrem Menü bereits!', category = 'error')
            return redirect(url_for('views.items'))

        else: 
            new_kategorie=Kategorie(kategorie=kategorie, restaurant_uid=current_user.uid)
            db.session.add(new_kategorie)
            db.session.commit()
            flash('Die eingegebene Kategorie wurde erfolgreich zum Menü hinzugefügt!' , category='success')
            return redirect(url_for('views.items'))
    
    return render_template("items.html",restaurant=current_user)


@views.route('/updateKategory', methods = ['GET','POST'])
@login_required
def updateKategory():
    if request.method =='POST':
        data = Kategorie.query.get(request.form.get('id'))

        kategorie = request.form.get('kategorie')

        kategorien = Kategorie.query.filter_by(restaurant_uid=current_user.uid, kategorie=kategorie).first()

        if kategorien:
                flash('Die eingegebene Kategorie existiert in Ihrem Menü bereits!', category = 'error')
                return redirect(url_for('views.items'))

        elif len(kategorie) == 0:
            flash('Geben Sie eine Kategorie ein!', category='error')  
            return redirect(url_for('views.items'))

        else:
            kategorieItems = Item.query.filter_by(restaurant_uid=current_user.uid)
            for kategorieItem in kategorieItems:
                print(kategorieItem.kategorie_kategorie)
                if  kategorieItem.kategorie_kategorie == data.kategorie:
                        kategorieItem.kategorie_kategorie = kategorie
            data.kategorie=kategorie
            db.session.commit()
            flash("Die Kategorie wurde erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.items'))

    return render_template("items.html",restaurant=current_user)

@views.route('/deleteKategory/<id>/', methods = ['GET','POST'])
@login_required
def deleteKategory(id):
    # Query the Kategorie to be deleted
    data = Kategorie.query.get(id)
    if not data:
        flash("Kategorie not found.", category='error')
        return redirect(url_for('views.items'))

    db.session.delete(data)
    db.session.commit()

    flash("Die Kategorie wurde erfolgreich aus dem Menü entfernt!", category="success")
    return redirect(url_for('views.items'))

@views.route('/addItems/<id>/', methods = ['GET','POST'])
@login_required
def addItems(id):
    print(id)
    data = Kategorie.query.get(id)
    print(data)
    kategorien = Kategorie.query.filter_by(restaurant_uid=current_user.uid).all()
    restaurant = Restaurant.query.get(current_user.uid)


    items1 = db.session.query(Item.id, Item.name, Item.beschreibung, Item.image_id, Item.preis,
                              Item.kategorie_kategorie, Image.name.label('image_name')
                              ).filter(Item.restaurant_uid==current_user.uid
                                , Item.kategorie_kategorie==data.kategorie, Image.id==Item.image_id).all()
    
    items2 = db.session.query(Item.id, Item.name, Item.beschreibung, Item.image_id, Item.preis,
                              Item.kategorie_kategorie,
                              ).filter(Item.restaurant_uid==current_user.uid
                                , Item.kategorie_kategorie==data.kategorie, Item.image_id == None).all()
    
    items = items1 + items2
    items.sort()

    notifications = Notification.query.filter_by(restaurant_uid=current_user.uid).all()
    anzahl = len(notifications)
    if anzahl == 1:
        flash("Sie haben 1 neue Bestellung!", category="success")
    if anzahl > 1:
            flash("Sie haben " + str(anzahl) + " neue Bestellungen!", category="success")
        
    images = Image.query.all()

    return render_template("addItems.html",restaurant=restaurant, items = items, kategorien = kategorien, kategorie = data.kategorie, anzahl=anzahl, images=images)


@views.route('/insert', methods = ['POST'])
@login_required
def insert():
    if request.method =='POST':
        postleitzahl = request.form['postleitzahl']

        plz = Lieferradius.query.filter_by(plz=postleitzahl, restaurant_uid=current_user.uid).first()
        if plz:
            flash('Die eingegebene Postleitzahl existiert in Ihrem Lieferradius bereits!', category = 'error')
            return redirect(url_for('views.deliveryRadius'))


        elif len(postleitzahl) != 5:
            flash('Die Postleitzahl muss genau 5 Zeichen haben!', category='error')  
            return redirect(url_for('views.deliveryRadius'))
        
        elif int(postleitzahl) <= 0:
            flash('Geben Sie eine gültige Postleitzahl ein!', category='error')  
            return redirect(url_for('views.deliveryRadius'))

        else: 
            new_postleitzahl=Lieferradius(plz=postleitzahl, restaurant_uid=current_user.uid)
            db.session.add(new_postleitzahl)
            db.session.commit()
            flash('Die eingegebene Postleitzahl wurde erfolgreich zum Lieferradius hinzugefügt!' , category='success')
            return redirect(url_for('views.deliveryRadius'))
    
    return render_template("deliveryRadius.html",restaurant=current_user)

@views.route('/insertItem', methods = ['POST'])
@login_required
def insertItem():
    if request.method =='POST':
        kategorie = request.form['kategorie']
        name = request.form['name']
        beschreibung = request.form['beschreibung']
        bild = request.files.get('bild_neu')
        preis = request.form['preis']

        # Check if a file was uploaded
        new_image_uploaded = bild and bild.filename != ''
        
        data = Kategorie.query.filter_by(kategorie=kategorie).first()

        # check if name already exists in db
        item = Item.query.filter_by(name=name, restaurant_uid=current_user.uid).first()
        

        if item:
            flash('Das eingegebene Item existiert in Ihrem Menü bereits!', category = 'error')     
            return redirect(url_for('views.items',id = data.id))
        
        
        if kategorie == 'Kategorie':
            flash('Wählen Sie eine gültige Kategorie!', category = 'error')
            return redirect(url_for('views.items', id = data.id))
        

        if (not item): 
            if new_image_uploaded:
                # process the new image
                image_data = bild.read()

                # we check the mime type, bcs we only want to accept certain file types
                mimetype = bild.mimetype

                if not mimetype in ['image/jpeg', 'image/png', 'image/gif', 'image/svg+xml', 'image/webp', 'image/bmp']:
                    flash("Nicht unterstütztes Bildformat", category="error")
                    return redirect(url_for('views.items'))

                new_image = Image(data=image_data, name=bild.filename, mimetype=bild.mimetype)
                db.session.add(new_image)
                db.session.commit()
                image_id = new_image.id # ID of the newly saved image
            else: 
                image_id = None
         

            new_item=Item(kategorie_kategorie=kategorie, name=name, beschreibung=beschreibung, image_id=image_id, preis=preis, restaurant_uid=current_user.uid)
            db.session.add(new_item)
            db.session.commit()

            flash('Das Item wurde erfolgreich zum Menü hinzugefügt!' , category='success')
            return redirect(url_for('views.addItems', id = data.id))
        

    return render_template("items.html",restaurant=current_user)

@views.route('/deleteItemImage<int:i_id>', methods = ['GET','POST'])
@login_required
def deleteItemImage(i_id): 

    item = Item.query.get(i_id) 
    
    print(f"Item Category: {item.kategorie_kategorie}, User ID: {current_user.uid}")

    if not item:
        flash('Item nicht gefunden', category='error')
        return redirect(url_for('views.items'))  # Default redirect if item not found
    
    if not item.kategorie_kategorie:
        flash("Das item hat keine Kategorie", category="error")
        return redirect(url_for('views.items'))

    kategorie = Kategorie.query.filter_by(restaurant_uid=current_user.uid, kategorie=item.kategorie_kategorie).first()

    if not kategorie:
        flash("Kategorie nicht gefunden", category="error")
        return redirect(url_for('views.items'))
    
    return_to = request.args.get('returnTo', 'items')

    if not item.image_id:
        flash("Kein Bild zum Löschen vorhanden", category="error")
        if return_to == 'addItems':
                kategorie_id = kategorie.id
                return redirect(url_for('views.addItems', id = kategorie.id))
        else:
            # Default to redirecting to 'items' if the parameter is not provided or different
            return redirect(url_for('views.items'))
        
    image = Image.query.get(item.image_id)   

    if not image:
        flash("Bild nicht gefunden", category="error")
        # Initialize return_to with a default value
        if return_to == 'addItems':
                kategorie_id = kategorie.id
                return redirect(url_for('views.addItems', id = kategorie.id))
        else:
            # Default to redirecting to 'items' if the parameter is not provided or different
            return redirect(url_for('views.items'))
   
    # deletion logic
    db.session.delete(image)
    flash("Das Bild wurde erfolgreich gelöscht!")
    db.session.commit()
    item.image_id = None
    db.session.commit()

    if return_to == 'addItems':
                kategorie_id = kategorie.id
                return redirect(url_for('views.addItems', id = kategorie.id))
    else:
        # Default to redirecting to 'items' if the parameter is not provided or different
        return redirect(url_for('views.items'))
  
@views.route('/deleteRestaurantImage', methods = ['GET','POST'])
@login_required
def deleteRestaurantImage():

    restaurant = Restaurant.query.filter_by(uid = current_user.uid).first()

    if not restaurant:
        flash("Restaurant existiert nicht", category="error")
        return redirect(url_for('views.settingsRestaurant'))
    
    if not restaurant.image_id:
        flash("Restaurant hat kein Bild", category="error")
        return redirect(url_for('views.settingsRestaurant'))
    
    image = Image.query.get(restaurant.image_id)

    if not image:
        flash("Bild existiert nicht", category="error")
        return redirect(url_for('views.settingsRestaurant'))
    
    # deletion logic
    db.session.delete(image)
    db.session.commit()
    restaurant.image_id = None
    db.session.commit()

    flash("Bild wurde erfolgreich gelöscht", category="success")
    return redirect(url_for('views.settingsRestaurant'))



@views.route('/updateItem', methods = ['GET','POST'])
@login_required
def updateItem():
    if request.method =='POST':
        # item id
        i_id = request.form.get('i_id')

        # current item
        data = Item.query.get(int(i_id))

        new_name = request.form.get('name')
        beschreibung = request.form.get('beschreibung')
        preis = request.form.get('preis')
        kategorie = request.form.get('kategorie')
        print("received category: " , kategorie)

        bild = request.files.get('bild')

        restaurant = Restaurant.query.get(current_user.uid)
        if restaurant.image_id:
            restaurantImage = Image.query.filter_by(id=restaurant.image_id).first()

        # Check if a file was uploaded
        new_image_uploaded = bild and bild.filename != ''

        # check if there's another item with the same name, excluding the current item
        duplicate_item = Item.query.filter(Item.id != i_id, Item.name == new_name, Item.restaurant_uid==current_user.uid).first()

        if duplicate_item:
            flash('Ein Item mit diesem Namen existiert bereits!', category='error')
            return redirect(url_for('views.items'))  


        item = db.session.query(
            Item.id, Item.name, Item.kategorie_kategorie, Item.preis, Item.beschreibung, Item.image_id       
            ).join(Image).filter(Item.restaurant_uid==current_user.uid, Item.name==new_name, 
            Item.kategorie_kategorie==kategorie, Item.beschreibung==beschreibung, Item.preis==preis).first()


        if (item and not new_image_uploaded):
                flash('Das Item existiert in Ihrem Menü bereits!', category = 'error')
                return redirect(url_for('views.items'))
        elif kategorie == 'Kategorie':
            flash('Wählen Sie eine gültige Kategorie!', category = 'error')
            return redirect(url_for('views.items'))
        
        else: 
            if new_image_uploaded:

                # process the new image
                image_data = bild.read()

                # we check the mime type, bcs we only want to accept certain file types
                mimetype = bild.mimetype

                if not mimetype in ['image/jpeg', 'image/png', 'image/gif', 'image/svg+xml', 'image/webp', 'image/bmp']:
                    flash("Nicht unterstütztes Bildformat", category="error")
                    return redirect(url_for('views.items'))

                # delete current image
                current_image = Image.query.filter_by(id = data.image_id).first()

                if current_image:
                    db.session.delete(current_image)
                    db.session.commit()  # Commit the deletion
                    data.image_id = None  # Reset the user's image_id to None for data integrity

                

                new_image = Image(data=image_data, name=bild.filename, mimetype=bild.mimetype)
                db.session.add(new_image)
                db.session.commit()
                data.image_id = new_image.id # update foreign key

            data.kategorie_kategorie=kategorie
            data.name=new_name
            data.beschreibung=beschreibung
            data.preis=preis
            db.session.commit()
            flash("Das Item wurde erfolgreich bearbeitet!", category="success")
            kategorieId = Kategorie.query.filter_by(kategorie=kategorie).first()
            return redirect(url_for('views.items'))

    return render_template("items.html",restaurant=current_user)


@views.route('/updateKategoryItem', methods = ['GET','POST'])
@login_required
def updateKategoryItem():
    if request.method =='POST':

        # item id
        i_id = request.form.get('i_id')

        # current item
        data = Item.query.get(i_id)

        new_name = request.form.get('name')
        beschreibung = request.form.get('beschreibung')
        bild = request.files.get('bild')
        preis = request.form.get('preis')
        kategorie = request.form.get('kategorie')

        # Check if a file was uploaded
        new_image_uploaded = bild and bild.filename != ''

        kategorieId = Kategorie.query.filter_by(kategorie=kategorie, restaurant_uid=current_user.uid).first()

        # check if there's another item with the same name, excluding the current item
        duplicate_item = Item.query.filter(Item.id != i_id, Item.name == new_name, Item.restaurant_uid == current_user.uid).first()

        if duplicate_item:
            flash('Ein Item mit diesem Namen existiert bereits!', category='error')
            return redirect(url_for('views.addItems', id=i_id))  

        item = db.session.query(
            Item.id, Item.name, Item.kategorie_kategorie, Item.preis, Item.beschreibung, Item.image_id       
            ).join(Image).filter(Item.restaurant_uid==current_user.uid, Item.name==new_name, 
            Item.kategorie_kategorie==kategorie, Item.beschreibung==beschreibung, Item.preis==preis).first()

        if item and not new_image_uploaded:
            flash('Das Item existiert in Ihrem Menü bereits!', category = 'error')
            return redirect(url_for('views.addItems', id = kategorieId.id))

        elif kategorie == 'Kategorie':
            flash('Wählen Sie eine gültige Kategorie!', category = 'error')
            return redirect(url_for('views.addItems', id = kategorieId.id))

        else: 
            if new_image_uploaded:
                # process the new image
                image_data = bild.read()

                # we check the mime type, bcs we only want to accept certain file types
                mimetype = bild.mimetype

                if not mimetype in ['image/jpeg', 'image/png', 'image/gif', 'image/svg+xml', 'image/webp', 'image/bmp']:
                    flash("Nicht unterstütztes Bildformat", category="error")
                    return redirect(url_for('views.addItems', id = kategorieId.id))
                
                # delete current image
                current_image = Image.query.filter_by(id = data.image_id).first()

                if current_image:
                    db.session.delete(current_image)
                    db.session.commit()  # Commit the deletion
                    data.image_id = None  # Reset the user's image_id to None for data integrity

                new_image = Image(data=image_data, name=bild.filename, mimetype=bild.mimetype)
                
                db.session.add(new_image)
                db.session.commit()
                data.image_id = new_image.id # update foreign key
            

            data.kategorie_kategorie=kategorie
            data.name=new_name
            data.beschreibung=beschreibung
            data.preis=preis
            db.session.commit()
            flash("Das Item wurde erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.addItems', id = kategorieId.id))

    return render_template("items.html",restaurant=current_user)

@views.route('/deleteItem/<id>/', methods = ['GET','POST'])
@login_required
def deleteItem(id):
    # Query the item to be deleted
    data = Item.query.get(id)
    if not data:
        flash("Item not found.", category='error')
        return redirect(url_for('views.items'))
    
    # Store category id before deletion
    kategorieId = Kategorie.query.filter_by(kategorie=data.kategorie_kategorie).first()

    if not kategorieId:
        flash("Die Kategorie des Items wurde nicht gefunden.", category="error")
        return redirect(url_for('views.items'))  # Redirect to items overview if category not found

    # Delete all cart items related to the item first
    CartItem.query.filter_by(item_id=id).delete()

    # Now it's safe to delete the item itself

    db.session.delete(data)
    db.session.commit()


    flash("Das Item wurde erfolgreich aus Ihrem Menü entfernt!", category="success")
    flash("Die zugehörigen Warenkorbinhalte wurden entsprechend angepasst", category="success")
    return redirect(url_for('views.addItems', id = kategorieId.id))


@views.route('/deleteItem_no_Kategorie', methods = ['GET','POST'])
@login_required
def deleteItem_no_Kategorie():
    # Query the item to be deleted
    id = request.form.get('i_id')

    data = Item.query.get(id)
    if not data:
        flash("Item not found.", category='error')
        return redirect(url_for('views.items'))

    # Delete all cart items related to the item first
    CartItem.query.filter_by(item_id=id).delete()

    # Now it's safe to delete the item itself
    db.session.delete(data)
    db.session.commit()


    flash("Das Item wurde erfolgreich aus Ihrem Menü entfernt!", category="success")
    flash("Die zugehörigen Warenkorbinhalte wurden entsprechend angepasst", category="success")
    return redirect(url_for('views.items'))

@views.route('/update', methods = ['GET','POST'])
@login_required
def update():
    if request.method =='POST':
        data = Lieferradius.query.get(request.form.get('id'))

        plz = request.form['postleitzahl']

        restaurantPostleitzahlen = Lieferradius.query.filter_by(restaurant_uid=current_user.uid, plz=plz).first()

        if restaurantPostleitzahlen:
                flash('Die eingegebene Postleitzahl existiert in Ihrem Lieferradius bereits!', category = 'error')
                return redirect(url_for('views.deliveryRadius'))

        elif len(plz) != 5:
            flash('Die Postleitzahl muss genau 5 Zeichen haben!', category='error')  
            return redirect(url_for('views.deliveryRadius'))

        else: 
            data.plz=plz
            db.session.commit()
            flash("Die Postleitzahl wurde erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.deliveryRadius'))

    return render_template("deliveryRadius.html",restaurant=current_user)

@views.route('/delete/<id>/', methods = ['GET','POST'])
@login_required
def delete(id):
    data = Lieferradius.query.get(id)
    db.session.delete(data)
    db.session.commit()

    flash("Die Postleitzahl wurde erfolgreich aus dem Lieferradius entfernt!", category="success")
    return redirect(url_for('views.deliveryRadius'))

@views.route('/updateHours', methods = ['GET','POST'])
@login_required
def updateHours():
    if request.method =='POST':
        data = Oeffnungszeit.query.get(request.form.get('id'))

        start1 = request.form['start1']
        ende1 = request.form['ende1']
        start2 = request.form['start2']
        ende2 = request.form['ende2']


        start1 = start1[:5]
        ende1 = ende1[:5]
        start2 = start2[:5]
        ende2 = ende2[:5]

        timeFormat = '%H:%M'

        if start1 == "":
            start1 = None
        else: 
            start1 = datetime.datetime.strptime(start1, timeFormat).time()
        if ende1 == "":
            ende1 = None
            data.flag1 = False
        elif ende1 == "00:00":
            ende1 = "23:59"
            ende1 = datetime.datetime.strptime(ende1, timeFormat).time()
            data.flag1 = True
        else: 
            ende1 = datetime.datetime.strptime(ende1, timeFormat).time()
            data.flag1 = False
        if start2 == "":
            start2 = None
        else: 
            start2 = datetime.datetime.strptime(start2, timeFormat).time()
        if ende2 == "":
            ende2 = None
            data.flag2 = False
        elif ende2 == "00:00":
            ende2 = "23:59"
            ende2 = datetime.datetime.strptime(ende2, timeFormat).time()
            data.flag2 = True
        else: 
            ende2 = datetime.datetime.strptime(ende2, timeFormat).time()
            data.flag2 = False


        """ # wenn start1 = 00:00 und ende1 = 00:00
        if start1 and ende1 and not start2 and not ende2 and (start1 == time(0,0)):
            data.start1 = start1
            data.ende2 = start2
            data.start2 = None
            data.ende2 = None
            db.session.commit()
            flash("Die Öffnungszeit wurde erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.openingHours')) """

        # checking incomplete time ranges
        # scenarios where a start or end time is missing
        if (not start1 and (ende1 or start2 or ende2)) or (start1 and not ende1) or (start2 and not ende2) or (not start2 and ende2):
            flash('Geben Sie eine gültige Öffnungszeit ein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
        # validating order
        elif start1 and start2 and start1 > start2:
            flash('Geben Sie eine gültige Öffnungszeit ein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
         # individual time range validity
        elif start1 and ende1 and start1 > ende1 :
            flash('Geben Sie eine gültige Öffnungszeit ein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
        # Ensuring Break Between Time Ranges:
        elif ende1 and start2 and ende1 > start2:
            flash('Geben Sie eine gültige Öffnungszeit ein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
        # individual time range validity
        elif start2 and ende2 and start2 > ende2:
            flash('Geben Sie eine gültige Öffnungszeit ein!', category = 'error')
            return redirect(url_for('views.openingHours'))

        # start and end can't be equal
        elif start1 and ende1 and (start1 == ende1):
            flash('Start und Ende können nicht gleich sein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
        # start and end can't be equal
        elif start2 and ende2 and (start2 == ende2):
            flash('Start und Ende können nicht gleich sein!', category = 'error')
            return redirect(url_for('views.openingHours'))
        
        else: 
            if start1 != data.start1:
                if start1 == "":
                    data.start1 = None
                else: 
                    data.start1 = start1
            if ende1 != data.ende1:
                if ende1 == "":
                    data.ende1 = None
                else: 
                    data.ende1 = ende1
            if start2 != data.start2:
                if start2 == "":
                    data.start2 = None
                else: 
                    data.start2 = start2
            if ende2 != data.ende2:
                if ende2 == "":
                    data.ende2 = None
                else: 
                    data.ende2 = ende2

            db.session.commit()
            flash("Die Öffnungszeit wurde erfolgreich bearbeitet!", category="success")
            return redirect(url_for('views.openingHours'))

    return render_template("openingHours.html",restaurant=current_user, flag1=data.flag1, flag2=data.flag2)



""" @views.route('/upload', methods=['POST'])
def upload_file():
    pic = request.files['bild']

    if not pic:
        flash("Kein Bild wurde hochgeladen", category="error")

    mimetype = pic.mimetype
    if not mimetype in ['image/jpeg', 'image/png', 'image/gif']:
        flash("Nicht unterstütztes Bildformat", category="error")

    pic.seek(0, os.SEEK_END)  # Move pointer to the end to get the file size
    size = pic.tell()  # Get the size of the file
    pic.seek(0)  # Reset file pointer to the start

    if size > 5 * 1024 * 1024: # 5 Megabytes
        flash("Das Bild ist zu groß", category="error")

    filename = secure_filename(pic.filename)
    new_image = Image(img=pic.read(), mimetype=mimetype, name=filename)
    db.session.add(new_image)
    db.session.commit()
    flash('Bild wurde hochgeladen', category="success")
    return jsonify({"image_id": new_image.id, "token": new_image.token})
 """
    

    

@views.route('/<int:id>')
@login_required
def get_image(id):
    # we query the db and find the row where the id is the one in the url
    # we take the data and serve it back to the user
    image = Image.query.filter_by(id=id).first()
    if not image:
        flash("Es wurde kein Bild gefunden", category="error")
    else:
        return Response(image.data, mimetype=image.mimetype)
    

