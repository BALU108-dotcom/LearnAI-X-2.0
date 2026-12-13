from datetime import date
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    department: str = "AI & Data Science"
    career_goal: str = "AI Engineer"

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class GoalIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    target_date: date | None = None
    minutes_per_day: int = Field(default=30, ge=5, le=600)

class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    level: int = Field(default=20, ge=0, le=100)
    target: int = Field(default=80, ge=0, le=100)

class SessionIn(BaseModel):
    topic: str = Field(min_length=2, max_length=180)
    minutes: int = Field(ge=1, le=1440)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=6000)

class ProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    department: str = Field(max_length=120)
    career_goal: str = Field(max_length=120)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    department: str
    career_goal: str
    role: str
