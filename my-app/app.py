import os
import secrets

from dotenv import load_dotenv
from flask import Flask

load_dotenv()

app = Flask(__name__)
application = app
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
