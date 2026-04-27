# модель доски заметок 

import sqlalchemy
from .db_session import SqlAlchemyBase
from sqlalchemy import orm


class Note(SqlAlchemyBase):
    __tablename__ = 'notes'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    content = sqlalchemy.Column(sqlalchemy.String)

    x = sqlalchemy.Column(sqlalchemy.Integer, default=0)
    y = sqlalchemy.Column(sqlalchemy.Integer, default=0)

    board_id = sqlalchemy.Column(sqlalchemy.Integer, sqlalchemy.ForeignKey('boards.id'))

    board = orm.relationship('Board')