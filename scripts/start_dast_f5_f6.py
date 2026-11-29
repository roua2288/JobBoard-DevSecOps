import os
import secrets
import tempfile
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash
from app import create_app

with tempfile.TemporaryDirectory(prefix="jobboard-dast-") as tmp:
    root = Path(tmp)
    database = root / "test.db"
    password = os.environ["DAST_PASSWORD"]

    app = create_app({
        "SECRET_KEY": secrets.token_hex(32),
        "DB_ENGINE": "sqlite",
        "DATABASE": str(database),
        "UPLOAD_FOLDER": str(root / "cvs"),
        "LAB_MODE": False,
        "TESTING": False
    })

    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0

    with sqlite3.connect(database) as db:
        for uid, name, email, role in [
            (1, "Test", "test@example.test", "recruiter"),
            (2, "Victime", "victime@example.test", "candidate"),
        ]:
            db.execute(
                "INSERT INTO users(id,name,email,password,role) VALUES(?,?,?,?,?)",
                (uid, name, email, generate_password_hash(password), role)
            )

    app.run(host="127.0.0.1", port=8002, debug=False)
