# модель задания 

from sqlalchemy import Table, Column, Integer, ForeignKey, String
from .db_session import SqlAlchemyBase
from sqlalchemy import orm
from sqlalchemy.orm import relationship


task_user = Table(
    'task_user',
    SqlAlchemyBase.metadata,
    Column('task_id', Integer, ForeignKey('tasks.id')),
    Column('user_id', Integer, ForeignKey('users.id'))
)

class Task(SqlAlchemyBase):
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    description = Column(String)
    status = Column(String, default='todo')
    
    user_id = Column(Integer, ForeignKey('users.id'))

    board_id = Column(Integer, ForeignKey('boards.id'))

    board = orm.relationship('Board', back_populates='tasks')
    files = orm.relationship('File', back_populates='task', cascade='all, delete')
    user = orm.relationship('User')
    users = relationship("User", secondary=task_user, back_populates='tasks')