from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
app.config['SECRET_KEY'] = 'secretkey'
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


# ---------------- MODELS ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False, unique=True)
    password = db.Column(db.String(150), nullable=False)


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    completed = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- AUTH ROUTES ----------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


# ---------------- MAIN TASK ROUTES ----------------
@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    if request.method == 'POST':
        task_content = request.form['content']
        due_date = request.form.get('due_date')

        if due_date:
            due_date = datetime.strptime(due_date, '%Y-%m-%d')

        new_task = Todo(content=task_content, due_date=due_date, user_id=current_user.id)
        db.session.add(new_task)
        db.session.commit()
        return redirect('/')

    else:
        filter_option = request.args.get('filter', 'all')

        if filter_option == 'completed':
            tasks = Todo.query.filter_by(user_id=current_user.id, completed=True).order_by(Todo.date_created.desc()).all()
        elif filter_option == 'pending':
            tasks = Todo.query.filter_by(user_id=current_user.id, completed=False).order_by(Todo.date_created.desc()).all()
        else:
            tasks = Todo.query.filter_by(user_id=current_user.id).order_by(Todo.date_created.desc()).all()

        return render_template('index.html', tasks=tasks)

@app.route('/complete/<int:id>')
@login_required
def complete(id):
    task = Todo.query.get_or_404(id)
    if task.user_id != current_user.id:
        flash("Unauthorized", "danger")
        return redirect(url_for('index'))

    task.completed = not task.completed  # Toggle complete/incomplete
    db.session.commit()
    flash('Task status updated!', 'info')
    return redirect(url_for('index'))


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    task = Todo.query.get_or_404(id)
    if task.user_id != current_user.id:
        flash("Unauthorized", "danger")
        return redirect(url_for('index'))

    if request.method == 'POST':
        task.content = request.form['content']
        due_date = request.form.get('due_date')
        task.due_date = datetime.strptime(due_date, '%Y-%m-%d') if due_date else None
        db.session.commit()
        flash('Task updated!', 'info')
        return redirect(url_for('index'))

    return render_template('edit.html', task=task)


@app.route('/delete/<int:id>')
@login_required
def delete(id):
    task = Todo.query.get_or_404(id)
    if task.user_id != current_user.id:
        flash("Unauthorized", "danger")
        return redirect(url_for('index'))

    db.session.delete(task)
    db.session.commit()
    flash('Task deleted!', 'warning')
    return redirect(url_for('index'))


# ---------------- MAIN ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
