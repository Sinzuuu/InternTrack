from flask_wtf import FlaskForm
from wtforms import TextAreaField, DateField, SubmitField, StringField
from wtforms.validators import DataRequired, Length, Optional, Email
from datetime import date


class LogEntryForm(FlaskForm):
    entry_date = DateField("Date", default=date.today, validators=[DataRequired()])
    content = TextAreaField(
        "What did you do today?",
        validators=[DataRequired(), Length(min=20, max=3000)],
        render_kw={"rows": 8, "placeholder": "Describe your activities, tasks, and learnings for the day..."},
    )
    submit = SubmitField("Save Log Entry")


class StudentProfileForm(FlaskForm):
    phone = StringField("Phone Number", validators=[Optional(), Length(max=20)])
    department = StringField("Department", validators=[DataRequired(), Length(max=100)])
    submit = SubmitField("Save Changes")


class PlacementRequestForm(FlaskForm):
    org_name = StringField("Organization Name", validators=[DataRequired(), Length(max=200)])
    org_address = StringField("Organization Address", validators=[Optional(), Length(max=300)])
    contact_name = StringField("Contact Person", validators=[Optional(), Length(max=128)])
    contact_email = StringField("Contact Email", validators=[Optional(), Email()])
    role_title = StringField("Role / Position", validators=[Optional(), Length(max=100)])
    start_date = DateField("Expected Start Date", validators=[Optional()])
    end_date = DateField("Expected End Date", validators=[Optional()])
    submit = SubmitField("Submit Request")
