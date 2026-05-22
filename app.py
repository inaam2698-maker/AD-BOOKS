import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-for-ad-books'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///books.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configure upload folder
UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db = SQLAlchemy(app)

class AdminUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    drive_link = db.Column(db.String(500), nullable=False)
    image_url = db.Column(db.String(500), nullable=True)  # URL for book cover image
    category = db.Column(db.String(100), nullable=True)  # Book category
    is_highlighted = db.Column(db.Boolean, default=False, nullable=False)
    # Removed image_filename column (now using image_url)

    def __repr__(self):
        return f'<Book {self.name}>'

# Create tables within application context and initialize default admin
with app.app_context():
    db.create_all()
    if not AdminUser.query.first():
        default_admin = AdminUser(
            username='admin',
            password_hash=generate_password_hash('password123')
        )
        db.session.add(default_admin)
        db.session.commit()

# --- Routes ---

@app.route('/')
def index():
    highlighted_books = Book.query.filter_by(is_highlighted=True).all()
    books = Book.query.filter_by(is_highlighted=False).all()
    return render_template('index.html', books=books, highlighted_books=highlighted_books)

@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = AdminUser.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            session['admin_logged_in'] = True
            session['admin_id'] = user.id
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
    return render_template('login.html')

@app.route('/admin/logout')
def logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_id', None)
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    books = Book.query.all()
    return render_template('dashboard.html', books=books)

@app.route('/admin/add-book', methods=['POST'])
def add_book():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    name = request.form.get('name')
    drive_link = request.form.get('drive_link')
    image_url = request.form.get('image_url')
    category = request.form.get('category')
    is_highlighted = 'is_highlighted' in request.form

    if name and drive_link and image_url and category:
        new_book = Book(name=name, drive_link=drive_link, image_url=image_url, category=category, is_highlighted=is_highlighted)
        db.session.add(new_book)
        db.session.commit()
        flash('Book added successfully!', 'success')
    else:
        flash('All fields are required.', 'error')

    return redirect(url_for('dashboard'))

@app.route('/admin/delete-book/<int:book_id>', methods=['POST'])
def delete_book(book_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    book = Book.query.get_or_404(book_id)
    # No image file to delete (using image URLs)

    db.session.delete(book)
    db.session.commit()
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('dashboard'))

# --- Admin Management Routes ---

@app.route('/admin/manage')
def manage_admins():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    admins = AdminUser.query.all()
    return render_template('manage_admins.html', admins=admins, current_user_id=session.get('admin_id'))

@app.route('/admin/add-admin', methods=['POST'])
def add_admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    username = request.form.get('username')
    password = request.form.get('password')
    
    if username and password:
        existing = AdminUser.query.filter_by(username=username).first()
        if existing:
            flash('Username already exists.', 'error')
        else:
            new_admin = AdminUser(username=username, password_hash=generate_password_hash(password))
            db.session.add(new_admin)
            db.session.commit()
            flash('New admin added successfully!', 'success')
    else:
        flash('Username and password are required.', 'error')
        
    return redirect(url_for('manage_admins'))

@app.route('/admin/edit-admin/<int:admin_id>', methods=['POST'])
def edit_admin(admin_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    admin = AdminUser.query.get_or_404(admin_id)
    new_username = request.form.get('username')
    new_password = request.form.get('password')
    
    if new_username:
        # Check if another admin already has this username
        existing = AdminUser.query.filter(AdminUser.username == new_username, AdminUser.id != admin_id).first()
        if existing:
            flash('Username already taken by another admin.', 'error')
            return redirect(url_for('manage_admins'))
        admin.username = new_username
        
    if new_password:
        admin.password_hash = generate_password_hash(new_password)
        
    db.session.commit()
    flash('Admin updated successfully!', 'success')
    return redirect(url_for('manage_admins'))

@app.route('/admin/delete-admin/<int:admin_id>', methods=['POST'])
def delete_admin(admin_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    if admin_id == session.get('admin_id'):
        flash('You cannot delete your own account while logged in.', 'error')
        return redirect(url_for('manage_admins'))
        
    admin = AdminUser.query.get_or_404(admin_id)
    db.session.delete(admin)
    db.session.commit()
    flash('Admin deleted successfully!', 'success')
    return redirect(url_for('manage_admins'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
