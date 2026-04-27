from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from data import db_session
from data.boards import Board
from data.notes import Note
from data.users import User

api = Blueprint('api', __name__)


# Создание нового стикера - текстового поля
@api.route('/add_note/<int:board_id>', methods=['POST'])
@login_required
def add_note(board_id):
    db_sess = db_session.create_session()
    board = db_sess.get(Board, board_id)
    user = db_sess.get(User, current_user.id)

    if not board or user not in board.users:
        return "Нет доступа"

    x = int(request.form.get('x', 0))
    y = int(request.form.get('y', 0))
    note = Note(board_id=board.id, x=x, y=y, content="Новая заметка")

    db_sess.add(note)
    db_sess.commit()

    return jsonify({
    "id": note.id,
    "x": note.x,
    "y": note.y,
    "content": note.content
    })

# Редактирования стикера
@api.route('/update_note/<int:note_id>', methods=['POST'])
@login_required
def update_note(note_id):
    db_sess = db_session.create_session()
    note = db_sess.get(Note, note_id)

    if not note:
        return "Ошибка"

    board = note.board
    user = db_sess.get(User, current_user.id)

    if not board or user not in board.users:
        return "Нет доступа"

    note.x = int(request.form.get('x', note.x))
    note.y = int(request.form.get('y', note.y))
    note.content = request.form.get('content', note.content)

    db_sess.commit()

    return "OK"