import os
import secrets

from flask import Flask

app = Flask(__name__)
application = app
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
