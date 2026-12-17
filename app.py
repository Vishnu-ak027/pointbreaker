import os
import re
import hmac
import secrets
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort, g)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from models import db, User, Profile, Career, Assessment, Recommendation
from seed_data import CAREERS
from recommendation_engine import (TECH_SKILLS, SOFT_SKILLS, INTERESTS, FIELDS,
                                   EDU_LEVELS, parse_list, recommend)

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///career.db"  # stored in instance/
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


# ---------- helpers ----------
def init_db():
    db.create_all()
    if Career.query.count() == 0:
        for data in CAREERS:
            db.session.add(Career(**data))
        db.session.commit()


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token
app.jinja_env.filters["csv"] = parse_list
app.jinja_env.globals["EDU_LEVELS"] = EDU_LEVELS


@app.before_request
def load_user_and_check_csrf():
    g.user = db.session.get(User, session["user_id"]) if "user_id" in session else None
    if request.method == "POST":
        sent = request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent, session.get("_csrf", "")):
            abort(400)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def latest_assessment(user):
    return (Assessment.query.filter_by(user_id=user.id)
            .order_by(Assessment.created_at.desc(), Assessment.id.desc()).first())


def current_recommendations(user):
    a = latest_assessment(user)
    if not a:
        return a, []
    recs = (Recommendation.query.filter_by(user_id=user.id, assessment_id=a.id)
            .order_by(Recommendation.rank).all())
    return a, recs


def clean(value, max_len):
    return (value or "").strip()[:max_len]


# ---------- public pages ----------
@app.route("/")
def index():
    return render_template("index.html", career_count=Career.query.count())


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = clean(request.form.get("username"), 30)
        email = clean(request.form.get("email"), 120).lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        errors = []
        if not USERNAME_RE.match(username):
            errors.append("Username must be 3-30 letters, numbers or underscores.")
        if not EMAIL_RE.match(email):
            errors.append("Enter a valid email address.")
        if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            errors.append("Password must be at least 8 characters with a letter and a number.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if not errors and User.query.filter((User.username == username) | (User.email == email)).first():
            errors.append("Username or email is already registered.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html", username=username, email=email)
        user = User(username=username, email=email)
        user.set_password(password)
        user.profile = Profile(full_name=username)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = clean(request.form.get("email"), 120).lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
        return render_template("login.html", email=email)
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------- authenticated pages ----------
@app.route("/dashboard")
@login_required
def dashboard():
    assessment, recs = current_recommendations(g.user)
    return render_template("dashboard.html", profile=g.user.profile, assessment=assessment, recs=recs)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    p = g.user.profile
    if request.method == "POST":
        name = clean(request.form.get("full_name"), 100)
        if not name:
            flash("Full name is required.", "danger")
        else:
            p.full_name = name
            p.education = clean(request.form.get("education"), 100)
            p.specialization = clean(request.form.get("specialization"), 100)
            p.skills = ", ".join(parse_list(clean(request.form.get("skills"), 500)))
            p.interests = ", ".join(parse_list(clean(request.form.get("interests"), 500)))
            p.strengths = clean(request.form.get("strengths"), 500)
            p.experience = clean(request.form.get("experience"), 1000)
            p.preferred_fields = ", ".join(parse_list(clean(request.form.get("preferred_fields"), 300)))
            db.session.commit()
            flash("Profile updated.", "success")
            return redirect(url_for("profile"))
    return render_template("profile.html", profile=p)


@app.route("/assessment", methods=["GET", "POST"])
@login_required
def assessment():
    p = g.user.profile
    if request.method == "POST":
        form = request.form
        try:
            level = int(form.get("education_level", ""))
        except ValueError:
            level = 0
        spec = clean(form.get("specialization"), 100)
        tech = [s for s in form.getlist("tech_skills") if s in TECH_SKILLS]
        soft = [s for s in form.getlist("soft_skills") if s in SOFT_SKILLS]
        interests = [s for s in form.getlist("interests") if s in INTERESTS]
        fields = [s for s in form.getlist("fields") if s in FIELDS]
        other = parse_list(clean(form.get("other_skills"), 300))[:15]
        errors = []
        if level not in EDU_LEVELS:
            errors.append("Select your education level.")
        if not spec:
            errors.append("Enter your specialization (e.g. Computer Applications).")
        if len(tech) + len(soft) + len(other) < 3:
            errors.append("Select at least 3 skills.")
        if not interests:
            errors.append("Select at least one interest.")
        if errors:
            for e in errors:
                flash(e, "danger")
            prev = {"tech": tech, "soft": soft, "interests": interests, "fields": fields,
                    "other": form.get("other_skills", ""), "spec": spec, "level": level}
            return render_template("assessment.html", profile=p, TECH=TECH_SKILLS, SOFT=SOFT_SKILLS,
                                   INTERESTS=INTERESTS, FIELDS=FIELDS, prev=prev)
        a = Assessment(user_id=g.user.id, education_level=level, specialization=spec,
                       tech_skills=",".join(tech), soft_skills=",".join(soft),
                       other_skills=",".join(other), interests=",".join(interests),
                       preferred_fields=",".join(fields))
        db.session.add(a)
        db.session.flush()
        user_data = {"skills": set(tech + soft + other), "interests": set(interests),
                     "fields": set(fields), "level": level, "specialization": spec}
        for rank, r in enumerate(recommend(user_data, Career.query.all()), start=1):
            db.session.add(Recommendation(
                user_id=g.user.id, assessment_id=a.id, career_id=r["career"].id, rank=rank,
                score=r["score"], matching=",".join(r["matching"]),
                missing=",".join(r["missing"]), reasons="\n".join(r["reasons"])))
        db.session.commit()
        flash("Assessment saved. Here are your recommendations.", "success")
        return redirect(url_for("recommendations"))
    last = latest_assessment(g.user)
    sel = {}
    if last:
        sel = {"tech": parse_list(last.tech_skills), "soft": parse_list(last.soft_skills),
               "interests": parse_list(last.interests), "fields": last.preferred_fields.split(","),
               "other": last.other_skills.replace(",", ", "), "spec": last.specialization,
               "level": last.education_level}
    return render_template("assessment.html", profile=p, TECH=TECH_SKILLS, SOFT=SOFT_SKILLS,
                           INTERESTS=INTERESTS, FIELDS=FIELDS, prev=sel)


@app.route("/recommendations")
@login_required
def recommendations():
    assessment, recs = current_recommendations(g.user)
    return render_template("recommendations.html", assessment=assessment, recs=recs)


@app.route("/career/<int:career_id>")
@login_required
def career_details(career_id):
    career = db.get_or_404(Career, career_id)
    assessment, recs = current_recommendations(g.user)
    rec = next((r for r in recs if r.career_id == career.id), None)
    return render_template("career_details.html", career=career, rec=rec)


@app.route("/skill-gap")
@login_required
def skill_gap():
    assessment, recs = current_recommendations(g.user)
    return render_template("skill_gap.html", assessment=assessment, recs=recs)


@app.route("/report")
@login_required
def career_report():
    assessment, recs = current_recommendations(g.user)
    return render_template("career_report.html", assessment=assessment, recs=recs, profile=g.user.profile)


# ---------- errors ----------
@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(500)
def handle_error(e):
    code = getattr(e, "code", 500)
    msg = {400: "Bad request or expired form. Please go back and try again.",
           404: "Page not found."}.get(code, "Something went wrong on our side.")
    return render_template("error.html", code=code, message=msg), code


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
