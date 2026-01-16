ADMIN_SECRET_CODE = "457ADMIN862"

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager,
    login_user,
    login_required,
    current_user,
    logout_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from extensions import db
from models import User, Post
import os

app = Flask(__name__)


app.config["SECRET_KEY"] = "secretkey123"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route("/")
def home():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template("home.html", posts=posts)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()
        if not user or not check_password_hash(user.password, password):
            flash("მონაცემები არასწორია")
            return redirect(url_for("login"))

        login_user(user)
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        admin_code = request.form.get("admin_code")

        if password != confirm_password:
            flash("პაროლები არ ემთხვევა")
            return redirect(url_for("register"))

        if User.query.filter_by(username=username).first():
            flash("ასეთი მომხმარებელი უკვე არსებობს")
            return redirect(url_for("register"))

        is_admin = False
        if admin_code:
            if admin_code == ADMIN_SECRET_CODE:
                is_admin = True
            else:
                flash("ადმინის კოდი არასწორია")
                return redirect(url_for("register"))

        user = User(
            username=username,
            password=generate_password_hash(password),
            is_admin=is_admin
        )

        db.session.add(user)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/dashboard")
@login_required
def dashboard():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template("dashboard.html", posts=posts)


@app.route("/add_post", methods=["POST"])
@login_required
def add_post():
    text = request.form.get("text")
    category = request.form.get("category")
    image = request.files.get("image")

    if not text or not category:
        return redirect(url_for("dashboard"))

    filename = None
    if image and image.filename:
        filename = secure_filename(image.filename)
        upload_path = os.path.join(app.root_path, "static/uploads")
        os.makedirs(upload_path, exist_ok=True)
        image.save(os.path.join(upload_path, filename))

    post = Post(
        text=text,
        image=filename,
        category=category,
        user_id=current_user.id
    )

    db.session.add(post)
    db.session.commit()

    return redirect(url_for("dashboard"))


@app.route("/delete_post/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)

    db.session.delete(post)
    db.session.commit()

    return redirect(url_for("dashboard"))


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
