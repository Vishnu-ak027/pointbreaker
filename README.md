# AI Career Guidance System (MCA Mini Project)

Flask + SQLite + Flask-SQLAlchemy + Bootstrap 5. No paid services, no API keys, no external AI.
Recommendations use a **transparent rule-based scoring algorithm** (not a trained ML model).
Bootstrap is loaded from a CDN, so the browser needs internet for styling (or download Bootstrap into `static/`).

## Run in Visual Studio Code (Windows)
Open the `ai_career_guidance` folder in VS Code, open a terminal (PowerShell or CMD):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
PowerShell blocked the activate script? Run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use CMD.

Open http://127.0.0.1:5000

The database (`instance/career.db`) is created and 16 sample careers are inserted automatically on first run
(`python app.py` does the initialisation). To reset, stop the app and delete `instance/career.db`.

## Optional secret key
Copy `.env.example` to `.env` and set `SECRET_KEY` to a long random string. A development default is used otherwise.

## Scoring (max 100)
Skills 55 + Interests 20 + Preferred field 10 + Education 15 (level 10, specialization keyword 5).

## Notes
Regulated professions (Doctor, Teacher, some Engineering roles) need recognised degrees and licences; short courses alone do not qualify you.
