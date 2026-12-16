import os
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# M2 (version vulnérable) : DEBUG=true vient du .env
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
# M1 (version vulnérable) : mot de passe admin écrit en clair dans le code
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

app = FastAPI(title="MiniApp", debug=DEBUG)


class Login(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/admin/login")
def admin_login(data: Login):
    if data.username == "admin" and data.password == ADMIN_PASSWORD:
        return {"message": "Bienvenue admin"}
    raise HTTPException(401, "Identifiants invalides")


@app.get("/users")
def users():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        rows = conn.execute("SELECT id, username, email FROM users").fetchall()
    return [{"id": r[0], "username": r[1], "email": r[2]} for r in rows]


@app.get("/crash")
def crash():
    # Erreur volontaire pour démontrer M2
    return 1 / 0
