import os
from pathlib import Path

# Ensure instance/ folder exists before SQLite tries to open it
Path(__file__).parent.joinpath("instance").mkdir(exist_ok=True)

from interntrack import create_app
from interntrack.extensions import db
from interntrack.models import User, Student, Organization, Placement, LogEntry, Evaluation, AuditLog

env = os.environ.get("FLASK_ENV", "development")
app = create_app(env)


@app.shell_context_processor
def make_shell_context():
    return dict(
        db=db, User=User, Student=Student,
        Organization=Organization, Placement=Placement,
        LogEntry=LogEntry, Evaluation=Evaluation, AuditLog=AuditLog,
    )


if __name__ == "__main__":
    app.run(debug=True)
