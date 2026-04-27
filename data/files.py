# модель файлов, прикреплённых к карточкам заданий

import sqlalchemy
from .db_session import SqlAlchemyBase
from sqlalchemy import orm


class File(SqlAlchemyBase):
    __tablename__ = 'files'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    original_name = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    filename = sqlalchemy.Column(sqlalchemy.String, nullable=False)

    task_id = sqlalchemy.Column(sqlalchemy.Integer, sqlalchemy.ForeignKey('tasks.id'))

    task = orm.relationship('Task', back_populates='files')