from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from forms import RegisterForm, LoginForm
from models import db, User, Student
import os

app = Flask(__name__, instance_relative_config=True)

current_working_directory = os.getcwd()
static_folder_path = app.static_folder
print(f"DEBUG: Current working directory (os.getcwd()): {current_working_directory}")
print(f"DEBUG: Flask static folder (app.static_folder): {static_folder_path}")
print(f"DEBUG: Does static folder exist at app.static_folder? {os.path.isdir(static_folder_path)}")
css_file_path = os.path.join(static_folder_path, 'css', 'style.css')
image_file_path = os.path.join(static_folder_path, 'images', 'TUP.png')
print(f"DEBUG: Expected style.css path: {css_file_path}")
print(f"DEBUG: Does style.css exist at expected path? {os.path.exists(css_file_path)}")
print(f"DEBUG: Expected TUP.png path: {image_file_path}")
print(f"DEBUG: Does TUP.png exist at expected path? {os.path.exists(image_file_path)}")


app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' 

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Home route
@app.route('/')
def home():
    return render_template('home.html', name="Atentar Neri Josh O", section = "BSECE-1A")

# About page
@app.route('/about')
def about():
    return render_template('about.html')

# Contact page
@app.route('/contact')
def contact():
    return render_template('contact.html')

# Add 404 Error Handler to app.py
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# Register new user
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        print("Form submitted")
        existing = User.query.filter_by(email=form.email.data).first()
        if existing:
            flash("Email already registered.")
            return redirect(url_for('register'))
        
        # ADMIN CHECK
        role = 'viewer'

        if form.email.data == "admin@tup.edu.ph":
            role = 'admin'
        
        hashed_pw = generate_password_hash(form.password.data)

        user = User(
            email=form.email.data,
            password=hashed_pw,
            role=role
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful!")
        return redirect(url_for('login'))
    else:
        print("Validation failed")
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        print("Form submitted!")
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        else:
            flash("Invalid email or password.")
    else:
        print("Validation failed")
    return render_template('login.html', form=form)

# Logout user
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))

# Display all students
@app.route('/students')
@login_required
def students():
    students = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=students)

# Add new student
@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    if current_user.role != 'admin':
        flash("Permission denied.")
        return redirect(url_for('students'))

    name = request.form['name']
    email = request.form['email']

    student = Student(
        full_name=name, 
        email=email
    )

    db.session.add(student)
    db.session.commit()

    flash("Student added successfully.")
    return redirect(url_for('students'))

# Delete a student
@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    if current_user.role != 'admin':
        flash("Permission denied.")
        return redirect(url_for('students'))

    student = Student.query.get_or_404(id)

    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.")
    return redirect(url_for('students'))

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
def allowed_file(filename):

    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():

    if request.method == 'POST':

        display_name = request.form['display_name']

        file = request.files['image']

        if file and allowed_file(file.filename):

            filename = secure_filename(file.filename)

            upload_path = os.path.join(
                app.static_folder,
                'uploads',
                filename
            )

            file.save(upload_path)

            current_user.display_name = display_name
            current_user.image_filename = filename

            db.session.commit()

            flash("Profile updated successfully.")

        else:
            flash("Invalid image format.")

    return render_template('profile.html')

# Step 9: Run the application and create the database if not yet created
if __name__ == '__main__':
    if not os.path.exists(os.path.join(app.instance_path, 'app.db')):
        os.makedirs(app.instance_path, exist_ok=True)
        with app.app_context():
            db.create_all()
    app.run(debug=True)