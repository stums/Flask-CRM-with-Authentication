# SQL - > Language for databases - > SQL Alchemy ORM
from flask import Flask, render_template, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
app = Flask(__name__)

# Setting up the Database and Model
app.secret_key = "your_secret_key"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
db = SQLAlchemy(app)

# DB Model (ORM -> Write SQL in Python)
class Task(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    content = db.Column(db.String(50), nullable = False)
    completed = db.Column(db.Integer, default=0)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)  
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)



    def __repr__(self):
        return f"{self.id} - {self.content}"

class User(db.Model):
    id:int = db.Column(db.Integer, primary_key=True)
    username:str = db.Column(db.String, nullable=False, unique=True)
    password_hash:str = db.Column(db.String, nullable=False)

    todos = db.relationship("Task", backref="user", lazy=True)


    def generate_password(self, password:str): #Register a new account
        self.password_hash = generate_password_hash(password)

    def check_password(self, password:str) -> bool: #Login to an existing account
        return check_password_hash(self.password_hash, password)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for('home'))
        return view(*args, **kwargs)
    return wrapped

@app.route("/")
def index():
    if "username" in session:
        return render_template('dashboard.html')
    return render_template("index.html")


@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]
    user = User.query.filter_by(username=username).first()
    
    if user and user.check_password(password):
        session["username"] = username
        session["user_id"] = user.id
        return redirect(url_for('dashboard'))

    else:
        return render_template('index.html', error="Invalid Stuff!")

@app.route("/register", methods=["POST"])
def register():
    username = request.form['username']
    password = request.form['password']

    user = User.query.filter_by(username=username).first()
    if user:
        return render_template('index.html, error="User Already Exists!')
    else:
        new_user = User(username=username)
        new_user.generate_password(password)

        db.session.add(new_user)
        db.session.commit()

        session["username"] = username
        session["user_id"] = new_user.id

        return redirect(url_for("dashboard"))
    




# Log out
@app.route("/logout")
def logout():
    session.pop('username', None)
    session.pop("user_id",None)
    return redirect(url_for("index"))


# Home Route
@app.route("/dashboard", methods=["POST","GET" ])
@login_required
def dashboard():
    if request.method == "POST":
        task_content = request.form.get("content","").strip()
        new_task = Task(content=task_content, user_id=session["user_id"])
        try:
            db.session.add(new_task)
            db.session.commit()
        except Exception as e:
            print(f"ERROR: {e}")
            return f"ERROR: {e}"

    tasks = (Task.query.filter_by(user_id=session["user_id"]).order_by(Task.date_created).all())
    return render_template("dashboard.html",username=session["username"] ,tasks=tasks)


@app.route("/delete/<int:id>") 
def delete(id):
    task_to_delete = Task.query.filter_by(id=id, user_id=session["user_id"]).first_or_404()
    try:
        db.session.delete(task_to_delete)
        db.session.commit()
    except Exception as e:
        print(f"ERROR: {e}")
    return redirect(url_for("dashboard"))

@app.route("/update/<int:id>", methods=["GET", "POST"])
def update(id):
    task = Task.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    if request.method == "POST":
        task.content = request.form['content']
        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template("update.html", task=task)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(host="127.0.0.1", port=5000, debug=True)
