from flask import Flask, render_template, request, redirect, send_from_directory, jsonify, url_for
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from werkzeug.utils import secure_filename

from data import db_session
from data.users import User
from data.tasks import Task
from data.files import File
from data.boards import Board
from data.notes_api import api

from forms.form_reg import RegisterForm
from forms.form_login import LoginForm
from forms.form_create_board import BoardForm

import os


app = Flask(__name__)
app.config['SECRET_KEY'] = 'yandexlyceum_secret_key'
app.config['WTF_CSRF_ENABLED'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    db_sess = db_session.create_session()
    return db_sess.get(User, user_id)


@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')


'''ЛОГИНЫ'''
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect('/')
    
    form = LoginForm()
    if form.validate_on_submit():
        db_sess = db_session.create_session()
        user = db_sess.query(User).filter(User.email == form.email.data).first()

        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            return redirect('/')

        return render_template('login.html', form=form, message='Неверный логин или пароль')
    return render_template('login.html', form=form)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect('/')

    form = RegisterForm()

    if form.validate_on_submit():
        if form.password.data != form.password_again.data:
            return render_template('register.html', form=form,
                                    message='Пароли не совпадают')

        db_sess = db_session.create_session()
        if db_sess.query(User).filter(User.email == form.email.data).first():
            return render_template('register.html', form=form,
                                    message='Пользователь с данным email уже существует')
        user = User(
            email=form.email.data,
            name=form.name.data
        )
        user.set_password(form.password.data)
        db_sess.add(user)
        db_sess.commit()
        
        login_user(user, remember=True)
        
        return redirect('/')

    return render_template('register.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')


'''ДОСКИ'''
# создание доски
@app.route('/create_board', methods=['GET', 'POST'])
@login_required
def create_board():
    form = BoardForm()
    
    if form.validate_on_submit():
        db_sess = db_session.create_session()
        cur_user = db_sess.query(User).filter(User.id == current_user.id).first()

        board = Board(
            title=form.title.data,
            leader_id=cur_user.id
        )

        board.users.append(cur_user)
        db_sess.add(board)
        db_sess.commit()

        return redirect('/boards')

    return render_template('create_board.html')


# посмотреть все доски
@app.route('/boards')
@login_required
def boards():
    db_sess = db_session.create_session()
    user = db_sess.query(User).filter(User.id == current_user.id).first()
    boards = user.boards
    
    return render_template('boards.html', boards=boards)


# удаление доски (может делать только лидер)
@app.route('/delete_board/<int:board_id>')
@login_required
def delete_board(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)

    if not board:
        return redirect('/boards')

    user = db_sess.query(User).filter(User.id == current_user.id).first()

    if board.leader_id != user.id:
        return redirect(url_for('error', message="Нет доступа"))

    db_sess.delete(board)
    db_sess.commit()

    return redirect('/boards')


# покинуть доску (лидер покинуть не может)
@app.route('/leave_board/<int:board_id>')
@login_required
def leave_board(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)
    cur_user = db_sess.query(User).filter(User.id == current_user.id).first()

    if not board:
        return redirect('/boards')

    if board.leader_id == cur_user.id:
        return "Лидер не может покинуть доску"

    if cur_user in board.users:
        board.users.remove(cur_user)
        db_sess.commit()

    return redirect('/boards')


# переход на доску
@app.route('/board/<int:board_id>')
@login_required
def board(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)

    if not board:
        return redirect('/boards')

    user = db_sess.get(User, current_user.id)

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа")) # TODO: тут и во всех подобных случаях, кидать на главный экран с сообщением об ошибке
    
    if user.id == board.leader_id:
        tasks = board.tasks
    else:
        tasks = [t for t in board.tasks if t.user_id == user.id or t.user_id == 0]

    return render_template('board.html', board=board, tasks=tasks)


# вход по ссылке-приглашению
@app.route('/join_board/<invite_code>')
def join_board(invite_code):
    db_sess = db_session.create_session()

    if current_user not in db_sess.query(User).all():
        return redirect('/register')
    
    board = db_sess.query(Board).filter(Board.invite_code == invite_code).first()
    cur_user = db_sess.query(User).filter(User.id == current_user.id).first()
    
    if not board:
        return "Доска не найдена"

    if cur_user not in board.users:
        board.users.append(cur_user)
        db_sess.commit()

    return redirect(f'/board/{board.id}')


# Пользователи доски
@app.route('/board_users/<int:board_id>', methods=['GET', 'POST'])
@login_required
def board_users(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)

    if not board:
        return redirect('/boards')

    user = db_sess.get(User, current_user.id)
    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    error = None

    if request.method == 'POST':
        if user.id != board.leader_id:
            return redirect(url_for('error', message="Нет доступа"))

        email = request.form.get('email')

        new_user = db_sess.query(User).filter(User.email == email).first()

        if not new_user:
            error = "Пользователь с такой почтой не найден"
        elif new_user in board.users:
            error = "Пользователь уже в доске"
        else:
            board.users.append(new_user)
            db_sess.commit()

        users = list(set(board.users))
        return render_template('board_users.html', board=board, users=users)

    return render_template('board_users.html', board=board, error=error)


'''ЗАДАЧИ'''
# Создание задачи
@app.route('/add_task/<int:board_id>', methods=['POST'])
@login_required
def add_task(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)
    user = db_sess.query(User).filter(User.id == current_user.id).first()

    if not board:
        return redirect('/boards')

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))
    user_id = request.form.get('user_id')
    print(user_id)
    
    task = Task(
        title=request.form.get('title'),
        description=request.form.get('description'),
        board_id=board.id,
        status='todo',
        user_id=user_id if user_id is not None else 0
    )

    db_sess.add(task)

    user_ids = request.form.getlist('users')

    for uid in user_ids:
        u = db_sess.get(User, int(uid))
        if u:
            task.users.append(u)

    if not task.users:
        task.users.append(user)

    db_sess.commit()
    
    files = request.files.getlist('files')

    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            origname = filename
            filename = f"{task.id}_{filename}"

            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(path)

            file = File(filename=filename, task_id=task.id, original_name=origname)

            db_sess.add(file)

    db_sess.commit()

    return redirect(f'/board/{board.id}')


# Удаление задачи
@app.route('/delete_task/<int:task_id>')
@login_required
def delete_task(task_id):
    db_sess = db_session.create_session()
    task = db_sess.get(Task, task_id)

    if not task:
        return redirect('/boards')

    board = task.board
    user = db_sess.query(User).filter(User.id == current_user.id).first()

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    db_sess.delete(task)
    db_sess.commit()

    return redirect(f'/board/{board.id}')


# Изменить статус задачи
@app.route('/update_task_status/<int:task_id>/<status>')
@login_required
def update_task_status(task_id, status):
    db_sess = db_session.create_session()
    task = db_sess.get(Task, task_id)

    if not task:
        return redirect('/boards')

    board = task.board
    user = db_sess.query(User).filter(User.id == current_user.id).first()

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    if status not in ['todo', 'in_progress', 'done']:
        return "Ошибка статуса"

    task.status = status
    db_sess.commit()

    return redirect(f'/board/{board.id}')


# Редактирование задачи
@app.route('/edit_task/<int:task_id>', methods=['POST'])
@login_required
def edit_task(task_id):
    db_sess = db_session.create_session()
    task = db_sess.get(Task, task_id)

    if not task:
        return redirect('/boards')

    board = task.board
    user = db_sess.query(User).filter(User.id == current_user.id).first()

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    title = request.form.get('title')
    description = request.form.get('description')
    user_id = request.form.get('user_id')

    if title:
        task.title = title
        task.description = description
        task.user_id = user_id if user_id is not None else 0

    db_sess.commit()
    
    files = request.files.getlist('files')

    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            origname = filename
            filename = f"{task.id}_{filename}"

            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(path)

            file = File(filename=filename, task_id=task.id, original_name=origname)
            db_sess.add(file)

    db_sess.commit()

    return redirect(f'/board/{board.id}')


'''ФАЙЛЫ'''
# Скачать файл
@app.route('/download_file/<filename>')
@login_required
def download_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)


# Удалить файл
@app.route('/delete_file/<int:file_id>')
@login_required
def delete_file(file_id):
    db_sess = db_session.create_session()
    file = db_sess.get(File, file_id)

    if not file:
        return redirect('/boards')

    task = file.task
    board = task.board
    user = db_sess.get(User, current_user.id)

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    # удаление с диска
    path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    if os.path.exists(path):
        os.remove(path)

    # удаляем из бд
    db_sess.delete(file)
    db_sess.commit()

    return redirect(f'/board/{board.id}')


'''ДОСКА ЗАМЕТОК'''
# Отображение доски 
@app.route('/board_canvas/<int:board_id>')
@login_required
def board_canvas(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)

    if not board:
        return redirect('/boards')

    user = db_sess.get(User, current_user.id)

    if user not in board.users:
        return redirect(url_for('error', message="Нет доступа"))

    notes = board.notes

    return render_template('board_canvas.html', board=board, notes=notes)


# Ошибки
@app.route('/error')
def error():
    message = request.args.get('message', 'Произошла ошибка')
    return render_template('error.html', message=message)

# TODO: при ошибках доступа сделать вылет на другой экран с сообщением об ошибке+

def main():
    db_session.global_init('./db/project.db')
    app.register_blueprint(api, url_prefix='/api')
    app.run(port=7777)


if __name__ == '__main__':
    main()
