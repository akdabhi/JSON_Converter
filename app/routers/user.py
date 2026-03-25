# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from app.database import SessionLocal
# from app import models, schemas

# router = APIRouter()


# # Dependency
# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()


# # ✅ CREATE USER
# @router.post("/users")
# def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
#     db_user = models.User(name=user.name, age=user.age)
#     db.add(db_user)
#     db.commit()
#     db.refresh(db_user)
#     return db_user


# # ✅ GET USERS
# @router.get("/users")
# def get_users(db: Session = Depends(get_db)):
#     return db.query(models.User).all()


# # ✅ UPDATE USER
# @router.put("/users/{id}")
# def update_user(id: int, user: schemas.UserCreate, db: Session = Depends(get_db)):
#     db_user = db.query(models.User).filter(models.User.id == id).first()

#     if not db_user:
#         raise HTTPException(status_code=404, detail="User not found")

#     db_user.name = user.name
#     db_user.age = user.age
#     db.commit()
#     return db_user


# # ✅ DELETE USER
# @router.delete("/users/{id}")
# def delete_user(id: int, db: Session = Depends(get_db)):
#     db_user = db.query(models.User).filter(models.User.id == id).first()

#     if not db_user:
#         raise HTTPException(status_code=404, detail="User not found")

#     db.delete(db_user)
#     db.commit()
#     return {"message": "User deleted"}
# This file is kept for compatibility but not used in the current version.
from fastapi import APIRouter

router = APIRouter()
