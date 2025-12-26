from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user
import sqlite3, os, threading
from epub_generator import run_batch

app = Flask(__name__)
app.secret_key = "CHANGE_ME"

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_EXCEL = os.path.join(BASE, "uploads/excel")
OUTPUT_DIR = os.path.join(BASE, "uploads/output")
DB = os.path.join(BASE, "users.db")

os.makedirs(UPLOAD_EXCEL, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

login_manager = LoginManager(app)
login_manager.login_view = "login"

class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("SELECT id, username FROM users WHERE id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return User(*row) if row else None

def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        password TEXT
    )""")
    cur.execute("INSERT OR IGNORE INTO users VALUES (1,'admin','admin')")
    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        cur.execute("SELECT id,password FROM users WHERE username=?", (u,))
        r = cur.fetchone()
        conn.close()
        if r and r[1] == p:
            login_user(User(r[0], u))
            return redirect("/dashboard")
        flash("Invalid login")
    return render_template("login.html")

@app.route("/dashboard", methods=["GET","POST"])
@login_required
def dashboard():
    if request.method == "POST":
        excel = request.files["excel"]
        width = int(request.form.get("width", 1200))
        path = os.path.join(UPLOAD_EXCEL, excel.filename)
        excel.save(path)
        threading.Thread(
            target=run_batch,
            args=(path, OUTPUT_DIR, width),
            daemon=True
        ).start()
        flash("Batch started. Refresh later.")
    return render_template("dashboard.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/")
