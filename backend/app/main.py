
import os
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

# =========================================================
# PROJECT PATHS AND ENVIRONMENT
# =========================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")

SERVE_FRONTEND = (
    os.getenv("SERVE_FRONTEND", "false").strip().lower() == "true"
)

# Detect the production frontend directory.
FRONTEND_CANDIDATES = [
    PROJECT_DIR / "frontend" / "dist",
    PROJECT_DIR / "frontend" / "build",
    PROJECT_DIR / "frontend",
]

FRONTEND_DIR = next(
    (
        path for path in FRONTEND_CANDIDATES
        if (path / "index.html").is_file()
    ),
    None
)

# =========================================================
# FASTAPI IMPORTS
# =========================================================

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Form
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from sqlalchemy.orm import Session
from sqlalchemy import func

from .database import Base, engine, get_db
from . import models, schemas

from .security import (
    hash_password,
    verify_password,
    create_access_token,
    current_user,
    admin_user
)

# =========================================================
# DATABASE INITIALIZATION
# =========================================================

Base.metadata.create_all(bind=engine)

# =========================================================
# APPLICATION INITIALIZATION
# =========================================================

app = FastAPI(
    title="LearnAI X API",
    version="2.0.0",
    description=(
        "Student learning, progress and career platform"
    )
)

# =========================================================
# CORS CONFIGURATION
# =========================================================

default_origins = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

cors_value = os.getenv(
    "CORS_ORIGINS",
    ",".join(default_origins)
)

origins = [
    origin.strip().rstrip("/")
    for origin in cors_value.split(",")
    if origin.strip()
]

# Also accept the separately deployed frontend URL.
frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")

if frontend_url and frontend_url not in origins:
    origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# =========================================================
# ROOT AND HEALTH CHECK
# =========================================================

@app.get("/")
def root():

    # Serve the actual website when frontend hosting is enabled.
    if SERVE_FRONTEND and FRONTEND_DIR:
        return FileResponse(
            FRONTEND_DIR / "index.html"
        )

    return {
        "status": "ok",
        "message": "Welcome to LearnAI X API",
        "service": "LearnAI X API",
        "version": "2.0.0",
        "health": "/api/health",
        "documentation": "/docs"
    }


@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "service": "LearnAI X API",
        "version": "2.0.0"
    }


# =========================================================
# AUTHENTICATION
# =========================================================

@app.post("/api/auth/register")
def register(
    data: schemas.RegisterIn,
    db: Session = Depends(get_db)
):

    email = data.email.lower().strip()

    existing_user = db.query(models.User).filter(
        func.lower(models.User.email) == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    user = models.User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        department=data.department,
        career_goal=data.career_goal
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    default_skills = [
        ("Python", 35),
        ("SQL", 28),
        ("Communication", 42),
        ("Data Analysis", 25)
    ]

    for name, level in default_skills:

        db.add(
            models.Skill(
                user_id=user.id,
                name=name,
                level=level,
                target=80
            )
        )

    db.commit()

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": schemas.UserOut.model_validate(user)
    }


@app.post("/api/auth/login")
def login(
    data: schemas.LoginIn,
    db: Session = Depends(get_db)
):

    email = data.email.lower().strip()

    user = db.query(models.User).filter(
        func.lower(models.User.email) == email
    ).first()

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": schemas.UserOut.model_validate(user)
    }


@app.post("/api/auth/token")
def login_for_swagger(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):

    email = username.lower().strip()

    user = db.query(models.User).filter(
        func.lower(models.User.email) == email
    ).first()

    if not user or not verify_password(
        password,
        user.password_hash
    ):

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }


@app.get(
    "/api/auth/me",
    response_model=schemas.UserOut
)
def me(user=Depends(current_user)):

    return user


# =========================================================
# STUDENT PROFILE
# =========================================================

@app.put(
    "/api/profile",
    response_model=schemas.UserOut
)
def update_profile(
    data: schemas.ProfileIn,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    user.full_name = data.full_name.strip()
    user.department = data.department
    user.career_goal = data.career_goal

    db.commit()
    db.refresh(user)

    return user


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.get("/api/dashboard")
def dashboard(
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    goals = db.query(models.Goal).filter_by(
        user_id=user.id
    ).all()

    skills = db.query(models.Skill).filter_by(
        user_id=user.id
    ).all()

    sessions = db.query(models.StudySession).filter_by(
        user_id=user.id
    ).all()

    week_start = date.today() - timedelta(days=6)

    weekly = db.query(models.StudySession).filter(
        models.StudySession.user_id == user.id,
        models.StudySession.studied_on >= week_start
    ).all()

    minutes = sum(s.minutes for s in weekly)

    completed = sum(
        1 for goal in goals if goal.completed
    )

    return {
        "user": schemas.UserOut.model_validate(user),

        "goals": {
            "total": len(goals),
            "completed": completed,

            "items": [
                {
                    "id": goal.id,
                    "title": goal.title,
                    "target_date": goal.target_date,
                    "minutes_per_day": goal.minutes_per_day,
                    "completed": goal.completed
                }
                for goal in goals
            ]
        },

        "skills": [
            {
                "id": skill.id,
                "name": skill.name,
                "level": skill.level,
                "target": skill.target
            }
            for skill in skills
        ],

        "weekly_minutes": minutes,
        "weekly_hours": round(minutes / 60, 1),
        "sessions_total": len(sessions),

        "completion": (
            round(completed / len(goals) * 100)
            if goals else 0
        )
    }


# =========================================================
# LEARNING GOALS
# =========================================================

@app.get("/api/goals")
def list_goals(
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    goals = db.query(models.Goal).filter_by(
        user_id=user.id
    ).order_by(
        models.Goal.created_at.desc()
    ).all()

    return [
        {
            "id": goal.id,
            "title": goal.title,
            "target_date": goal.target_date,
            "minutes_per_day": goal.minutes_per_day,
            "completed": goal.completed
        }
        for goal in goals
    ]


@app.post("/api/goals")
def add_goal(
    data: schemas.GoalIn,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    goal = models.Goal(
        user_id=user.id,
        title=data.title.strip(),
        target_date=data.target_date,
        minutes_per_day=data.minutes_per_day
    )

    db.add(goal)
    db.commit()
    db.refresh(goal)

    return {
        "id": goal.id,
        "title": goal.title,
        "completed": goal.completed
    }


@app.patch("/api/goals/{goal_id}")
def toggle_goal(
    goal_id: int,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    goal = db.query(models.Goal).filter_by(
        id=goal_id,
        user_id=user.id
    ).first()

    if not goal:
        raise HTTPException(
            status_code=404,
            detail="Goal not found"
        )

    goal.completed = not goal.completed

    db.commit()

    return {
        "id": goal.id,
        "completed": goal.completed
    }


@app.delete("/api/goals/{goal_id}")
def delete_goal(
    goal_id: int,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    goal = db.query(models.Goal).filter_by(
        id=goal_id,
        user_id=user.id
    ).first()

    if not goal:
        raise HTTPException(
            status_code=404,
            detail="Goal not found"
        )

    db.delete(goal)
    db.commit()

    return {"ok": True}


# =========================================================
# SKILL MANAGEMENT
# =========================================================

@app.get("/api/skills")
def list_skills(
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    skills = db.query(models.Skill).filter_by(
        user_id=user.id
    ).all()

    return [
        {
            "id": skill.id,
            "name": skill.name,
            "level": skill.level,
            "target": skill.target
        }
        for skill in skills
    ]


@app.post("/api/skills")
def add_skill(
    data: schemas.SkillIn,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    skill = models.Skill(
        user_id=user.id,
        name=data.name,
        level=data.level,
        target=data.target
    )

    db.add(skill)
    db.commit()
    db.refresh(skill)

    return {
        "id": skill.id,
        "name": skill.name,
        "level": skill.level,
        "target": skill.target
    }


@app.patch("/api/skills/{skill_id}")
def update_skill(
    skill_id: int,
    data: schemas.SkillIn,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    skill = db.query(models.Skill).filter_by(
        id=skill_id,
        user_id=user.id
    ).first()

    if not skill:
        raise HTTPException(
            status_code=404,
            detail="Skill not found"
        )

    skill.name = data.name
    skill.level = data.level
    skill.target = data.target

    db.commit()

    return {"ok": True}


# =========================================================
# STUDY SESSIONS
# =========================================================

@app.post("/api/sessions")
def log_session(
    data: schemas.SessionIn,
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    row = models.StudySession(
        user_id=user.id,
        topic=data.topic,
        minutes=data.minutes,
        studied_on=date.today()
    )

    db.add(row)
    db.commit()

    return {
        "ok": True,
        "message": "Study session recorded"
    }


# =========================================================
# WEEKLY ACTIVITY
# =========================================================

@app.get("/api/activity/weekly")
def weekly_activity(
    user=Depends(current_user),
    db: Session = Depends(get_db)
):

    start = date.today() - timedelta(days=6)

    rows = db.query(
        models.StudySession.studied_on,
        func.sum(models.StudySession.minutes)
    ).filter(
        models.StudySession.user_id == user.id,
        models.StudySession.studied_on >= start
    ).group_by(
        models.StudySession.studied_on
    ).all()

    lookup = {
        str(day): minutes
        for day, minutes in rows
    }

    return [
        {
            "date": str(start + timedelta(days=i)),
            "minutes": lookup.get(
                str(start + timedelta(days=i)),
                0
            )
        }
        for i in range(7)
    ]


# =========================================================
# AI STUDY ASSISTANT
# =========================================================

@app.post("/api/assistant/chat")
def assistant(
    data: schemas.ChatIn,
    user=Depends(current_user)
):

    key = os.getenv("OPENAI_API_KEY")

    if key:

        try:
            from openai import OpenAI

            client = OpenAI(api_key=key)

            response = client.chat.completions.create(
                model=os.getenv(
                    "OPENAI_MODEL",
                    "gpt-4o-mini"
                ),

                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are LearnAI X, a supportive study "
                            "assistant. Explain clearly with examples "
                            "and practical steps. Do not claim to access "
                            "student records unless supplied."
                        )
                    },
                    {
                        "role": "user",
                        "content": data.message
                    }
                ],

                max_tokens=900
            )

            return {
                "reply": response.choices[0].message.content,
                "mode": "live-ai"
            }

        except Exception:
            # Continue with guided responses if AI is unavailable.
            pass

    msg = data.message.lower()

    if "python" in msg:

        reply = (
            "Start with variables, data types, conditions, loops, "
            "functions and lists. Try this mini task: build a marks "
            "calculator, then extend it to read multiple students "
            "from a list."
        )

    elif "machine learning" in msg or "ml" in msg:

        reply = (
            "Machine learning finds patterns from examples. "
            "Example: train a model on house sizes and prices, "
            "evaluate its errors, then use it to estimate a new "
            "house price. Workflow: collect → clean → split → "
            "train → evaluate → improve."
        )

    elif "resume" in msg:

        reply = (
            "A strong fresher resume includes contact and portfolio "
            "links, a 2-line summary, technical skills, 2–3 projects "
            "with measurable outcomes, internships, certifications, "
            "education and achievements. Keep it concise and tailor "
            "it to each role."
        )

    elif "interview" in msg:

        reply = (
            "Try this practice routine: 1) 60-second introduction, "
            "2) explain one project using problem–approach–result, "
            "3) revise OOP, DBMS and SQL, "
            "4) solve one coding problem aloud, "
            "5) prepare two questions for the interviewer."
        )

    elif "note" in msg or "summary" in msg:

        reply = (
            "I can help structure notes. Use: 1. Definition, "
            "2. Key points, 3. Working/process, 4. Simple example, "
            "5. Advantages, 6. Limitations, "
            "7. Quick revision questions. Add your topic "
            "for tailored notes."
        )

    else:

        reply = (
            "Let's break this into manageable steps. First, define "
            "the outcome you want. Next, learn one core concept, "
            "practice it with a small example, and finish by "
            "explaining what you built in your own words. "
            "Share your subject or skill and I'll make a focused plan."
        )

    return {
        "reply": reply,
        "mode": "guided-demo"
    }


# =========================================================
# CAREER RECOMMENDATIONS
# =========================================================

@app.get("/api/career/recommendations")
def career(user=Depends(current_user)):

    return {
        "goal": user.career_goal,

        "roles": [
            {
                "title": "AI / ML Engineer",
                "skills": [
                    "Python",
                    "Statistics",
                    "Machine Learning"
                ],
                "reason": (
                    "A strong path for building intelligent applications."
                )
            },

            {
                "title": "Data Analyst",
                "skills": [
                    "SQL",
                    "Excel",
                    "Data Visualization"
                ],
                "reason": "Turn data into useful decisions."
            },

            {
                "title": "Software Developer",
                "skills": [
                    "Java or Python",
                    "DSA",
                    "Git"
                ],
                "reason": "Build and maintain real-world applications."
            }
        ]
    }


@app.post("/api/career/resume-tips")
def resume_tips(user=Depends(current_user)):

    return {
        "headline": (
            f"{user.full_name} | {user.department} Student | "
            f"Aspiring {user.career_goal}"
        ),

        "sections": [
            "Professional summary (2–3 lines)",
            "Technical skills relevant to the target role",
            "Two or three projects: problem, tools, contribution and outcome",
            "Internships, certifications and achievements",
            "Education and portfolio / GitHub links"
        ],

        "tip": (
            "Use action verbs, quantify results where truthful, "
            "and keep a fresher resume concise."
        )
    }


@app.get("/api/career/interview-question")
def interview_question(user=Depends(current_user)):

    return {
        "question": (
            "Tell me about a project you built. What problem did it solve, "
            "what was your contribution, and what would you improve next?"
        ),

        "framework": (
            "Use Problem → Approach → Your contribution → Result → Learning."
        )
    }


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.get("/api/admin/overview")
def admin_overview(
    user=Depends(admin_user),
    db: Session = Depends(get_db)
):

    return {
        "students": db.query(models.User).filter_by(
            role="student"
        ).count(),

        "goals": db.query(models.Goal).count(),

        "courses": db.query(models.Course).count(),

        "study_sessions": db.query(
            models.StudySession
        ).count()
    }


@app.get("/api/admin/students")
def admin_students(
    user=Depends(admin_user),
    db: Session = Depends(get_db)
):

    students = db.query(models.User).filter_by(
        role="student"
    ).order_by(
        models.User.created_at.desc()
    ).all()

    return [
        {
            "id": student.id,
            "full_name": student.full_name,
            "email": student.email,
            "department": student.department,
            "career_goal": student.career_goal,

            "created_at": (
                student.created_at.isoformat()
                if student.created_at else None
            )
        }
        for student in students
    ]


# =========================================================
# COURSES
# =========================================================

@app.get("/api/courses")
def courses(db: Session = Depends(get_db)):

    course_list = db.query(models.Course).filter_by(
        active=True
    ).all()

    return [
        {
            "id": course.id,
            "title": course.title,
            "category": course.category,
            "level": course.level,
            "duration": course.duration,
            "description": course.description
        }
        for course in course_list
    ]


@app.post("/api/admin/courses")
def create_course(
    data: dict,
    user=Depends(admin_user),
    db: Session = Depends(get_db)
):

    required = ["title", "category"]

    if any(not data.get(field) for field in required):

        raise HTTPException(
            status_code=422,
            detail="title and category are required"
        )

    course = models.Course(
        title=str(data["title"])[:180],
        category=str(data["category"])[:80],
        level=str(data.get("level", "Beginner"))[:40],
        duration=str(data.get("duration", "4 weeks"))[:40],
        description=str(data.get("description", ""))
    )

    db.add(course)
    db.commit()
    db.refresh(course)

    return {
        "id": course.id,
        "title": course.title
    }


# =========================================================
# FRONTEND STATIC FILE SERVING
# =========================================================

class SPAStaticFiles(StaticFiles):
    """
    Serve frontend assets and support client-side SPA routes.
    Unknown API paths must not return index.html.
    """

    async def get_response(self, path, scope):

        response = await super().get_response(path, scope)

        if response.status_code == 404:

            if path == "api" or path.startswith("api/"):
                return response

            return await super().get_response(
                "index.html",
                scope
            )

        return response


# =========================================================
# OPTIONAL FRONTEND MOUNTING
# =========================================================

if SERVE_FRONTEND:

    if FRONTEND_DIR is None:

        raise RuntimeError(
            "Frontend index.html was not found. "
            "Build your frontend first or set SERVE_FRONTEND=false. "
            f"Checked: {FRONTEND_CANDIDATES}"
        )

    app.mount(
        "/",
        SPAStaticFiles(
            directory=str(FRONTEND_DIR),
            html=True
        ),
        name="frontend"
    )
