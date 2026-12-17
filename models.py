from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    profile = db.relationship("Profile", backref="user", uselist=False, cascade="all, delete-orphan")
    assessments = db.relationship("Assessment", backref="user", cascade="all, delete-orphan")
    recommendations = db.relationship("Recommendation", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    full_name = db.Column(db.String(100), default="")
    education = db.Column(db.String(100), default="")
    specialization = db.Column(db.String(100), default="")
    skills = db.Column(db.Text, default="")
    interests = db.Column(db.Text, default="")
    strengths = db.Column(db.Text, default="")
    experience = db.Column(db.Text, default="")
    preferred_fields = db.Column(db.Text, default="")


class Career(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_education = db.Column(db.Text, nullable=False)
    min_level = db.Column(db.Integer, default=3)          # 1..5 (see EDU_LEVELS)
    edu_keywords = db.Column(db.Text, default="")         # specialization keywords
    skills = db.Column(db.Text, nullable=False)           # comma separated
    interests = db.Column(db.Text, nullable=False)        # comma separated
    learning_topics = db.Column(db.Text, nullable=False)  # comma separated
    development = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, default="")                # regulated-profession notice


class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    education_level = db.Column(db.Integer, nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    tech_skills = db.Column(db.Text, default="")
    soft_skills = db.Column(db.Text, default="")
    other_skills = db.Column(db.Text, default="")
    interests = db.Column(db.Text, default="")
    preferred_fields = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    recommendations = db.relationship("Recommendation", backref="assessment", cascade="all, delete-orphan")


class Recommendation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessment.id"), nullable=False)
    career_id = db.Column(db.Integer, db.ForeignKey("career.id"), nullable=False)
    rank = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Float, nullable=False)
    matching = db.Column(db.Text, default="")
    missing = db.Column(db.Text, default="")
    reasons = db.Column(db.Text, default="")  # one reason per line
    career = db.relationship("Career")
