from flask_wtf import FlaskForm
from wtforms import IntegerField, BooleanField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional


class EvaluationForm(FlaskForm):
    grade = IntegerField(
        "Grade (1–10)",
        validators=[DataRequired(), NumberRange(min=1, max=10)],
    )
    attendance = BooleanField("Student was present / attended this week")
    comments = TextAreaField(
        "Comments",
        validators=[Optional()],
        render_kw={"rows": 5, "placeholder": "Provide feedback on the student's performance..."},
    )
    submit = SubmitField("Submit Evaluation")
