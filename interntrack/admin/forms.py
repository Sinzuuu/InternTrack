from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField, SelectField, PasswordField, SubmitField,
    DateField, BooleanField, TextAreaField
)
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError
from ..models import User, ALL_ROLES


class UserForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(2, 128)])
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    role = SelectField("Role", choices=[(r, r.capitalize()) for r in ALL_ROLES])
    password = PasswordField("Password (leave blank to keep current)", validators=[Optional(), Length(min=6)])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save User")


class OrganizationForm(FlaskForm):
    name = StringField("Organization Name", validators=[DataRequired(), Length(2, 200)])
    address = StringField("Address", validators=[Optional(), Length(max=300)])
    sector = StringField("Sector / Industry", validators=[Optional(), Length(max=100)])
    contact_name = StringField("Contact Person", validators=[Optional(), Length(max=128)])
    contact_email = StringField("Contact Email", validators=[Optional(), Email()])
    contact_phone = StringField("Contact Phone", validators=[Optional(), Length(max=30)])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save Organization")


class PlacementForm(FlaskForm):
    student_id = SelectField("Student", coerce=int, validators=[DataRequired()])
    organization_id = SelectField("Organization", coerce=int, validators=[DataRequired()])
    mentor_id = SelectField("Industry Mentor", coerce=int, validators=[DataRequired()])
    role_title = StringField("Role / Job Title", validators=[Optional(), Length(max=100)])
    start_date = DateField("Start Date", validators=[Optional()])
    end_date = DateField("End Date", validators=[Optional()])
    status = SelectField(
        "Status",
        choices=[("pending", "Pending"), ("active", "Active"), ("completed", "Completed")],
    )
    submit = SubmitField("Save Placement")


class AnnouncementForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    body = TextAreaField("Message", validators=[DataRequired()], render_kw={"rows": 5})
    is_active = BooleanField("Publish immediately", default=True)
    submit = SubmitField("Save Announcement")


class BulkPlacementForm(FlaskForm):
    csv_file = FileField("CSV File", validators=[DataRequired(), FileAllowed(["csv"], "CSV files only")])
    submit = SubmitField("Upload & Process")
