from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os
from flask_login import LoginManager
from datetime import time

db = SQLAlchemy()
DB_NAME = "database.db"


#Application erstellen

#Route = verschiedene Seiten der Application
def create_app():
     app = Flask(__name__)
     app.config['SECRET_KEY'] = 'hjshjhdjah kjshkjdhjs'
     app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_NAME}'
     app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

     db.init_app(app)

     login_manager = LoginManager()
     login_manager.login_view = 'auth.login' # view wenn man noch nicht eingelogged ist
     login_manager.init_app(app)

     from .views import views 
     from .auth import auth
     

     app.register_blueprint(views, url_prefix='/')
     app.register_blueprint(auth, url_prefix='/')

     from .models import User, Customer, Restaurant, Oeffnungszeit, Item
     
     
     with app.app_context():

          db.create_all()
          
     
     @login_manager.user_loader
     def load_user(uid):
          return User.query.get(int(uid))
          

     return app

