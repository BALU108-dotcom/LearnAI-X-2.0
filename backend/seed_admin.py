"""Create or promote an administrator account. Run from backend after installing requirements."""
import os, getpass
from app.database import Base, engine, SessionLocal
from app.models import User
from app.security import hash_password
Base.metadata.create_all(bind=engine)
email=input("Admin email: ").strip().lower(); name=input("Admin full name: ").strip(); password=getpass.getpass("Admin password (8+ chars): ")
if len(password)<8: raise SystemExit("Password must contain at least 8 characters")
db=SessionLocal(); user=db.query(User).filter(User.email==email).first()
if user: user.role="admin"; user.full_name=name; user.password_hash=hash_password(password)
else: db.add(User(full_name=name,email=email,password_hash=hash_password(password),role="admin"))
db.commit(); db.close(); print("Administrator account ready.")
