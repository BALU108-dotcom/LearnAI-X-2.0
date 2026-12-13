import os
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import Base, engine, get_db
from . import models, schemas
from .security import hash_password, verify_password, create_access_token, current_user, admin_user

Base.metadata.create_all(bind=engine)
app = FastAPI(title="LearnAI X API", version="2.0.0", description="Student learning, progress and career platform")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health(): return {"status": "ok", "service": "LearnAI X API", "version": "2.0.0"}

@app.post("/api/auth/register")
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(models.User).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = models.User(full_name=data.full_name.strip(), email=email, password_hash=hash_password(data.password), department=data.department, career_goal=data.career_goal)
    db.add(user); db.commit(); db.refresh(user)
    for name, level in [("Python", 35), ("SQL", 28), ("Communication", 42), ("Data Analysis", 25)]:
        db.add(models.Skill(user_id=user.id, name=name, level=level, target=80))
    db.commit()
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": schemas.UserOut.model_validate(user)}

@app.post("/api/auth/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(func.lower(models.User.email) == data.email.lower()).first()
    if not user or not verify_password(data.password, user.password_hash): raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": schemas.UserOut.model_validate(user)}

@app.post("/api/auth/token")
def login_for_swagger(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(
        func.lower(models.User.email) == username.lower()
    ).first()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }

@app.get("/api/auth/me", response_model=schemas.UserOut)
def me(user=Depends(current_user)): return user

@app.put("/api/profile", response_model=schemas.UserOut)
def update_profile(data: schemas.ProfileIn, user=Depends(current_user), db: Session=Depends(get_db)):
    user.full_name=data.full_name.strip(); user.department=data.department; user.career_goal=data.career_goal; db.commit(); db.refresh(user); return user

@app.get("/api/dashboard")
def dashboard(user=Depends(current_user), db: Session=Depends(get_db)):
    goals=db.query(models.Goal).filter_by(user_id=user.id).all()
    skills=db.query(models.Skill).filter_by(user_id=user.id).all()
    sessions=db.query(models.StudySession).filter_by(user_id=user.id).all()
    today=date.today(); week_start=today-timedelta(days=6)
    weekly=db.query(models.StudySession).filter(models.StudySession.user_id==user.id, models.StudySession.studied_on>=week_start).all()
    minutes=sum(s.minutes for s in weekly)
    done=sum(1 for g in goals if g.completed)
    return {"user": schemas.UserOut.model_validate(user), "goals":{"total":len(goals),"completed":done,"items":[{"id":g.id,"title":g.title,"target_date":g.target_date,"minutes_per_day":g.minutes_per_day,"completed":g.completed} for g in goals]}, "skills":[{"id":s.id,"name":s.name,"level":s.level,"target":s.target} for s in skills], "weekly_minutes":minutes,"weekly_hours":round(minutes/60,1),"sessions_total":len(sessions),"completion":round(done/len(goals)*100) if goals else 0}

@app.get("/api/goals")
def list_goals(user=Depends(current_user), db: Session=Depends(get_db)):
    return [{"id":g.id,"title":g.title,"target_date":g.target_date,"minutes_per_day":g.minutes_per_day,"completed":g.completed} for g in db.query(models.Goal).filter_by(user_id=user.id).order_by(models.Goal.created_at.desc()).all()]

@app.post("/api/goals")
def add_goal(data: schemas.GoalIn, user=Depends(current_user), db: Session=Depends(get_db)):
    goal=models.Goal(user_id=user.id,title=data.title.strip(),target_date=data.target_date,minutes_per_day=data.minutes_per_day); db.add(goal); db.commit(); db.refresh(goal); return {"id":goal.id,"title":goal.title,"completed":goal.completed}

@app.patch("/api/goals/{goal_id}")
def toggle_goal(goal_id:int, user=Depends(current_user), db:Session=Depends(get_db)):
    goal=db.query(models.Goal).filter_by(id=goal_id,user_id=user.id).first()
    if not goal: raise HTTPException(404,"Goal not found")
    goal.completed=not goal.completed; db.commit(); return {"id":goal.id,"completed":goal.completed}

@app.delete("/api/goals/{goal_id}")
def delete_goal(goal_id:int, user=Depends(current_user), db:Session=Depends(get_db)):
    goal=db.query(models.Goal).filter_by(id=goal_id,user_id=user.id).first()
    if not goal: raise HTTPException(404,"Goal not found")
    db.delete(goal); db.commit(); return {"ok":True}

@app.get("/api/skills")
def list_skills(user=Depends(current_user), db:Session=Depends(get_db)):
    return [{"id":s.id,"name":s.name,"level":s.level,"target":s.target} for s in db.query(models.Skill).filter_by(user_id=user.id).all()]

@app.post("/api/skills")
def add_skill(data:schemas.SkillIn, user=Depends(current_user), db:Session=Depends(get_db)):
    skill=models.Skill(user_id=user.id,name=data.name,level=data.level,target=data.target); db.add(skill); db.commit(); db.refresh(skill); return {"id":skill.id,"name":skill.name,"level":skill.level,"target":skill.target}

@app.patch("/api/skills/{skill_id}")
def update_skill(skill_id:int, data:schemas.SkillIn, user=Depends(current_user), db:Session=Depends(get_db)):
    skill=db.query(models.Skill).filter_by(id=skill_id,user_id=user.id).first()
    if not skill: raise HTTPException(404,"Skill not found")
    skill.name=data.name; skill.level=data.level; skill.target=data.target; db.commit(); return {"ok":True}

@app.post("/api/sessions")
def log_session(data:schemas.SessionIn, user=Depends(current_user), db:Session=Depends(get_db)):
    row=models.StudySession(user_id=user.id,topic=data.topic,minutes=data.minutes,studied_on=date.today()); db.add(row); db.commit(); return {"ok":True,"message":"Study session recorded"}

@app.get("/api/activity/weekly")
def weekly_activity(user=Depends(current_user), db:Session=Depends(get_db)):
    start=date.today()-timedelta(days=6); rows=db.query(models.StudySession.studied_on,func.sum(models.StudySession.minutes)).filter(models.StudySession.user_id==user.id,models.StudySession.studied_on>=start).group_by(models.StudySession.studied_on).all()
    lookup={str(day):mins for day,mins in rows}
    return [{"date":str(start+timedelta(days=i)),"minutes":lookup.get(str(start+timedelta(days=i)),0)} for i in range(7)]

@app.post("/api/assistant/chat")
def assistant(data:schemas.ChatIn, user=Depends(current_user)):
    key=os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            client=OpenAI(api_key=key)
            response=client.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),messages=[{"role":"system","content":"You are LearnAI X, a supportive study assistant. Explain clearly with examples and practical steps. Do not claim to access student records unless supplied."},{"role":"user","content":data.message}],max_tokens=900)
            return {"reply":response.choices[0].message.content,"mode":"live-ai"}
        except Exception:
            pass
    msg=data.message.lower()
    if "python" in msg: reply="Start with variables, data types, conditions, loops, functions and lists. Try this mini task: build a marks calculator, then extend it to read multiple students from a list."
    elif "machine learning" in msg or "ml" in msg: reply="Machine learning finds patterns from examples. Example: train a model on house sizes and prices, evaluate its errors, then use it to estimate a new house price. Workflow: collect → clean → split → train → evaluate → improve."
    elif "resume" in msg: reply="A strong fresher resume includes: contact and portfolio links, a 2-line summary, technical skills, 2–3 projects with measurable outcomes, internships/certifications, education and achievements. Keep it to one page and tailor it to each role."
    elif "interview" in msg: reply="Try this practice routine: 1) 60-second introduction, 2) explain one project using problem–approach–result, 3) revise OOP, DBMS and SQL, 4) solve one coding problem aloud, 5) prepare two questions for the interviewer."
    elif "note" in msg or "summary" in msg: reply="I can help structure notes. Use: 1. Definition, 2. Key points, 3. Working/process, 4. Simple example, 5. Advantages, 6. Limitations, 7. Quick revision questions. Add your topic for tailored notes."
    else: reply="Let's break this into manageable steps. First, define the outcome you want. Next, learn one core concept, practice it with a small example, and finish by explaining what you built in your own words. Share your subject or skill and I'll make a focused plan."
    return {"reply":reply,"mode":"guided-demo"}

@app.get("/api/career/recommendations")
def career(user=Depends(current_user)):
    return {"goal":user.career_goal,"roles":[{"title":"AI / ML Engineer","skills":["Python","Statistics","Machine Learning"],"reason":"A strong path for building intelligent applications."},{"title":"Data Analyst","skills":["SQL","Excel","Data Visualization"],"reason":"Turn data into useful decisions."},{"title":"Software Developer","skills":["Java or Python","DSA","Git"],"reason":"Build and maintain real-world applications."}]}

@app.post("/api/career/resume-tips")
def resume_tips(user=Depends(current_user)):
    return {"headline":f"{user.full_name} | {user.department} Student | Aspiring {user.career_goal}","sections":["Professional summary (2–3 lines)","Technical skills relevant to the target role","Two or three projects: problem, tools, contribution and outcome","Internships, certifications and achievements","Education and portfolio / GitHub links"],"tip":"Use action verbs, quantify results where truthful, and keep a fresher resume concise."}

@app.get("/api/career/interview-question")
def interview_question(user=Depends(current_user)):
    return {"question":"Tell me about a project you built. What problem did it solve, what was your contribution, and what would you improve next?","framework":"Use Problem → Approach → Your contribution → Result → Learning."}

@app.get("/api/admin/overview")
def admin_overview(user=Depends(admin_user), db:Session=Depends(get_db)):
    return {"students":db.query(models.User).filter_by(role="student").count(),"goals":db.query(models.Goal).count(),"courses":db.query(models.Course).count(),"study_sessions":db.query(models.StudySession).count()}

@app.get("/api/admin/students")
def admin_students(user=Depends(admin_user), db:Session=Depends(get_db)):
    return [{"id":u.id,"full_name":u.full_name,"email":u.email,"department":u.department,"career_goal":u.career_goal,"created_at":u.created_at.isoformat()} for u in db.query(models.User).filter_by(role="student").order_by(models.User.created_at.desc()).all()]

@app.get("/api/courses")
def courses(db:Session=Depends(get_db)):
    return [{"id":c.id,"title":c.title,"category":c.category,"level":c.level,"duration":c.duration,"description":c.description} for c in db.query(models.Course).filter_by(active=True).all()]

@app.post("/api/admin/courses")
def create_course(data:dict, user=Depends(admin_user), db:Session=Depends(get_db)):
    required=["title","category"]
    if any(not data.get(k) for k in required): raise HTTPException(422,"title and category are required")
    course=models.Course(title=str(data["title"])[:180],category=str(data["category"])[:80],level=str(data.get("level","Beginner"))[:40],duration=str(data.get("duration","4 weeks"))[:40],description=str(data.get("description","")))
    db.add(course); db.commit(); db.refresh(course); return {"id":course.id,"title":course.title}

# Serve the web client from the same FastAPI origin (recommended for deployment).
frontend = Path(__file__).resolve().parents[2] / "frontend"
if frontend.exists(): app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")
