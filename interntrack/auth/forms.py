from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from ..models import User, ALL_ROLES, ROLE_STUDENT, ROLE_MENTOR


class LoginForm(FlaskForm):
    identity = StringField("Username or Email", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(2, 128)])
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    role = SelectField(
        "I am a",
        choices=[(ROLE_STUDENT, "Student"), (ROLE_MENTOR, "Industry Mentor")],
        default=ROLE_STUDENT,
    )
    matric_no = StringField("Matriculation Number")
    department = StringField("Department")
    password = PasswordField("Password", validators=[DataRequired(), Length(6)])
    confirm = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create Account")

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("Username already taken.")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError("Email already registered.")
