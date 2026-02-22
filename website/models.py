from  . import db
from flask_login import UserMixin
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from datetime import datetime
from enum import Enum
import uuid


class User(db.Model, UserMixin):
    uid = db.Column(db.Integer, primary_key=True, unique=True)
    email = db.Column(db.String(150), unique = True, nullable=False)
    passwort = db.Column(db.String(150), nullable=False)
    straße = db.Column(db.String(150), nullable=False)
    hausnummer = db.Column(db.String(10), nullable=False)
    plz = db.Column(db.Integer, nullable=False)
    customer = db.relationship('Customer', backref='user')
    restaurant = db.relationship('Restaurant', backref='user')
    lieferRadius = db.relationship('Lieferradius', backref='restaurant')
    öffnungszeiten = db.relationship('Oeffnungszeit', backref='restaurant')
    items = db.relationship('Item', backref='restaurant')
    kategorien = db.relationship('Kategorie', backref='restaurant')
    flag = db.Column(db.String(100), nullable = False) # True = Customer, False = Restaurant

    orders = db.relationship('Order', backref='restaurant')

    def get_id(self):
           return (self.uid)

class Customer(User): #Vererbung
    cid = db.Column(db.Integer, primary_key=True, unique=True)
    uid = db.Column(db.Integer, db.ForeignKey('user.uid'))
    vorname = db.Column(db.String(150), nullable=False)
    nachname = db.Column(db.String(150), nullable=False)

class Restaurant(User):
    rid = db.Column(db.Integer, primary_key=True)
    uid = db.Column(db.Integer, db.ForeignKey('user.uid'))
    restaurantName = db.Column(db.String(150), nullable=False)
    beschreibung = db.Column(db.String(1000), nullable=False)

    image_id = db.Column(db.Integer, db.ForeignKey('image.id'))
    image1 = db.relationship('Image', backref='restaurant')

    # bestellhistorie Kunde/Restaurant??

class Lieferradius(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    plz = db.Column(db.Integer)
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('user.uid'))

    def __init(self, plz, restaurant_id):
        self.plz=plz
        self.restaurant_id=restaurant_id

class Oeffnungszeit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tag = db.Column(db.String(150))
    start1 = db.Column(db.Time)
    ende1 = db.Column(db.Time)
    start2 = db.Column(db.Time)
    ende2 = db.Column(db.Time)
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('user.uid'))
    flag1 = db.Column(db.Boolean, default=False)
    flag2 = db.Column(db.Boolean, default=False)

""" item_cartItem = db.Table('item_cartItem',
    db.Column('item_id', db.Integer, db.ForeignKey('item.id')),
    db.Column('cartItem_id', db.Integer, db.ForeignKey('cartItem.id'))
) """

class Item(db.Model, UserMixin): # used to store static info about products -> name, price, info (it doesn't change frequently) 
    id = db.Column(db.Integer, primary_key=True, unique=True)
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('user.uid'), nullable=False)
    name = db.Column(db.String(50),nullable=False)
    kategorie_kategorie = db.Column(db.String(150),db.ForeignKey('kategorie.kategorie', onupdate ='CASCADE')) 
    preis = db.Column(db.Float, nullable=False)
    beschreibung = db.Column(db.String(150), nullable=False)

    # M cartItems belong to 1 item
    cartItems = db.relationship('CartItem', backref='item')

    image_id = db.Column(db.Integer, db.ForeignKey('image.id'))
    image2 = db.relationship('Image', backref='item')

    # Unique Constraint für die Kombination aus name und restaurant_uid
    __table_args__ = (db.UniqueConstraint('name', 'restaurant_uid'), {})

class Kategorie(db.Model,UserMixin):
    id = db.Column(db.Integer, primary_key=True, unique = True) 
    item = db.relationship('Item', backref='kategorie')
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('user.uid'), nullable=False)
    kategorie = db.Column(db.String(150))
    #position = db.Column(db.Integer, nullable=False)

    


class CartItem(db.Model, UserMixin):
    # used to represent items added to the shopping cart 
    # we store dynamic info's about the item such as the associated product and the quantity
    # when a user adds a product to the cart, a cart item is created or updated
    id = db.Column(db.Integer, primary_key=True, unique=True)
    customer_uid = db.Column(db.Integer, db.ForeignKey('user.uid'), nullable=False)
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('restaurant.uid'), nullable=False)

    # N cartItems belong to 1 item
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    item_name = db.Column(db.String(50), nullable=False)
    item_beschreibung = db.Column(db.String(255), nullable=False)
    
    image_id = db.Column(db.Integer, db.ForeignKey('image.id'))
    image3 = db.relationship('Image', backref='cartItem')

    item_preis = db.Column(db.Float, nullable = False)
    # N cartItems belong to 1 order
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'))

    quantity = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)

    

    def get_restaurant(self):
        return self.item.restaurant_uid

    
class OrderStatus(Enum):
    IN_BEARBEITUNG = 'In Bearbeitung'
    IN_ZUBEREITUNG = 'In Zubereitung'
    STORNIERT = 'Storniert'
    ABGESCHLOSSEN = 'Abgeschlossen'
    
class Order(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True, unique=True)
    customer_uid = db.Column(db.Integer, db.ForeignKey('user.uid'), nullable=False)
    restaurant_uid = db.Column(db.Integer, db.ForeignKey('restaurant.uid'), nullable=False)
    extra_wish = db.Column(db.String(500))
    total = db.Column(db.Float, nullable=False)
    creationDate = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.IN_BEARBEITUNG) # In Bearbeitung be 'In Zubereitung', 'Storniert' and 'Abgeschlossen'    
    

    # 1 order can have N cartItems
    orderItems2 = db.relationship('OrderItem', backref='order')



class OrderItem(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True, unique=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    item_id = db.Column(db.Integer, nullable=False)
    item_name = db.Column(db.String(50), nullable=False)
    item_beschreibung = db.Column(db.String(255), nullable=False)
    item_menge = db.Column(db.Integer, nullable = False)
    item_preis = db.Column(db.Float, nullable = False)
    image_id = db.Column(db.Integer, db.ForeignKey('image.id'))

    image4 = db.relationship('Image', backref='orderItem')

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True, nullable=False)
    restaurant_uid = db.Column(db.Integer)
class StatusChanged (db.Model):
    id = db.Column(db.Integer, primary_key=True, nullable=False)
    customer_uid = db.Column(db.Integer)

class Image(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # since an Image needs to be uploaded before the Restaurant/Item gets created

    # will contain image buffer data
    data = db.Column(db.LargeBinary, nullable=False)
    name = db.Column(db.Text, nullable=False)
    mimetype = db.Column(db.Text, nullable=False)



    
