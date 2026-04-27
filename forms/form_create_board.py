from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired


class BoardForm(FlaskForm):
    title = StringField('Название доски', validators=[DataRequired()])
    submit = SubmitField('Создать')