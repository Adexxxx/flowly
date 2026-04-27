# модель доски - рабочей области со совими заметками и заданиями

import sqlalchemy
from .db_session import SqlAlchemyBase
from sqlalchemy import orm
import random


# таблица, которая связывает доску с пользователями, которые имеют к ней доступ
association_table = sqlalchemy.Table('users_to_boards', SqlAlchemyBase.metadata,
                                    sqlalchemy.Column('user_id', sqlalchemy.Integer, sqlalchemy.ForeignKey('users.id')),
                                    sqlalchemy.Column('board_id', sqlalchemy.Integer, sqlalchemy.ForeignKey('boards.id')))


class Board(SqlAlchemyBase):
    __tablename__ = 'boards'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    title = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    leader_id = sqlalchemy.Column(sqlalchemy.Integer, sqlalchemy.ForeignKey('users.id'))
    invite_code = sqlalchemy.Column(sqlalchemy.String, unique=True, default=lambda: ''.join(random.choices('1234567890qwertyuiopasdfghjklzxcvbnm', k=7)))
    
    users = orm.relationship('User', back_populates='boards', secondary='users_to_boards')

    leader = orm.relationship('User', foreign_keys=[leader_id])
    tasks = orm.relationship('Task', back_populates='board')
    notes = orm.relationship('Note', back_populates='board')
    