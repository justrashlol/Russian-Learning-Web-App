from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class DictionaryWord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    russian = db.Column(db.String(100), unique=True, nullable=False)
    meaning = db.Column(db.String(255), nullable=False)
