"""Rule-based career matching. This is NOT a machine-learning model.

Score (max 100):
  55  skills      : matched required skills / total required skills
  20  interests   : overlap between user interests and career interests
  10  field       : career category is one of the user's preferred fields
  15  education   : 10 for meeting the minimum level (partial otherwise)
                    + 5 if specialization contains a career keyword
"""
import re

EDU_LEVELS = {1: "High School", 2: "Diploma / ITI", 3: "Bachelor's Degree",
              4: "Master's Degree (incl. MCA / MBA)", 5: "Doctorate"}

TECH_SKILLS = ["python", "java", "javascript", "html", "css", "sql", "git", "data structures",
               "algorithms", "statistics", "excel", "data visualization", "machine learning",
               "mathematics", "cloud computing", "linux", "networking", "security fundamentals",
               "ethical hacking", "ui design", "prototyping", "biology", "anatomy",
               "subject knowledge", "teaching", "structural analysis", "cad design", "physics",
               "thermodynamics", "circuits", "accounting", "taxation", "business analysis",
               "requirements gathering", "seo", "social media", "content writing",
               "general knowledge", "current affairs", "reasoning"]

SOFT_SKILLS = ["communication", "teamwork", "leadership", "creativity", "critical thinking",
               "problem solving", "time management", "empathy", "attention to detail",
               "public speaking"]

INTERESTS = ["coding", "data analysis", "web design", "cloud and networks", "cyber security",
             "healthcare", "teaching", "construction", "machines", "electronics", "finance",
             "business", "marketing", "public service", "creative design", "research"]

FIELDS = ["Technology", "Healthcare", "Education", "Engineering", "Finance & Business",
          "Marketing & Design", "Government"]


def parse_list(text):
    """'Python, SQL;excel' -> ['python', 'sql', 'excel'] (lowercase, unique, ordered)."""
    items = []
    for part in re.split(r"[,\n;]", text or ""):
        part = part.strip().lower()
        if part and part not in items:
            items.append(part)
    return items


def score_career(user, career):
    required = parse_list(career.skills)
    matching = [s for s in required if s in user["skills"]]
    missing = [s for s in required if s not in user["skills"]]
    skill_pts = 55 * len(matching) / len(required) if required else 0

    c_interests = parse_list(career.interests)
    common = [i for i in c_interests if i in user["interests"]]
    interest_pts = 20 * min(1, len(common) / max(1, min(2, len(c_interests))))

    field_pts = 10 if career.category in user["fields"] else 0

    level_pts = 10 if user["level"] >= career.min_level else 10 * user["level"] / career.min_level
    keywords = parse_list(career.edu_keywords)
    spec = user["specialization"].lower()
    kw_hit = [k for k in keywords if k in spec]
    edu_pts = level_pts + (5 if kw_hit else 0)

    total = round(min(100, skill_pts + interest_pts + field_pts + edu_pts), 1)

    reasons = []
    if matching:
        reasons.append(f"You already have {len(matching)} of {len(required)} key skills: {', '.join(matching)}.")
    else:
        reasons.append("None of the key skills for this career are in your assessment yet.")
    if common:
        reasons.append(f"Your interests match this career: {', '.join(common)}.")
    if field_pts:
        reasons.append(f"It belongs to your preferred field: {career.category}.")
    if user["level"] >= career.min_level:
        reasons.append("Your education level meets the usual minimum for this career.")
    else:
        reasons.append(f"This career usually needs: {EDU_LEVELS[career.min_level]} or higher.")
    if kw_hit:
        reasons.append(f"Your specialization ({user['specialization']}) is relevant.")

    return {"career": career, "score": total, "matching": matching, "missing": missing, "reasons": reasons}


def recommend(user, careers, top_n=5):
    results = [score_career(user, c) for c in careers]
    results.sort(key=lambda r: (-r["score"], r["career"].title))
    return results[:top_n]
