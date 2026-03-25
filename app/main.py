from fastapi import FastAPI
from app.routers import user
from app.routers import file_upload

app = FastAPI()

app.include_router(user.router)
app.include_router(file_upload.router)


# @app.get("/")
# def home():
#     return {"message": "FastAPI is working 🚀"}
