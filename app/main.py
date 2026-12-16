# Application corrigée : M1 à M6
import datetime
import os

import jwt
import psycopg
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# M2 corrigé : debug désactivé par défaut
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
# M1 corrigé : mot de passe lu depuis la variable ADMIN_PASSWORD (obligatoire)
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
# M6 corrigé : secret JWT fort, obligatoire (plus de valeur par défaut "changeme")
JWT_SECRET = os.environ["JWT_SECRET"]
# M3 corrigé : origine autorisée configurable, plus de wildcard
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "http://localhost:3000")

app = FastAPI(title="MiniApp", debug=DEBUG)

# M3 corrigé : seule l'origine de confiance est autorisée
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class Login(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/admin/login")
def admin_login(data: Login):
    if data.username == "admin" and data.password == ADMIN_PASSWORD:
        token = jwt.encode(
            {
                "sub": "admin",
                "role": "admin",
                "exp": datetime.datetime.now(datetime.timezone.utc)
                + datetime.timedelta(hours=1),
            },
            JWT_SECRET,
            algorithm="HS256",
        )
        return {"access_token": token}
    raise HTTPException(401, "Identifiants invalides")


@app.post("/session/login")
def session_login(data: Login, response: Response):
    # M4 corrigé : cookie avec HttpOnly et Secure
    if data.username == "admin" and data.password == ADMIN_PASSWORD:
        token = jwt.encode(
            {
                "sub": "admin",
                "role": "admin",
                "exp": datetime.datetime.now(datetime.timezone.utc)
                + datetime.timedelta(hours=1),
            },
            JWT_SECRET,
            algorithm="HS256",
        )
        response.set_cookie(
            key="session",
            value=token,
            httponly=True,
            secure=True,
            samesite="lax",
        )
        return {"message": "Session créée"}
    raise HTTPException(401, "Identifiants invalides")


@app.get("/session/me")
def session_me(request: Request):
    token = request.cookies.get("session", "")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Session invalide")
    return {"user": payload["sub"], "role": payload["role"]}


@app.get("/admin/panel")
def admin_panel(authorization: str = Header(default="")):
    token = authorization.replace("Bearer ", "")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Token invalide")
    if payload.get("role") != "admin":
        raise HTTPException(403, "Accès refusé")
    return {"message": "Panneau admin secret", "user": payload["sub"]}


@app.get("/users")
def users():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        rows = conn.execute("SELECT id, username, email FROM users").fetchall()
    return [{"id": r[0], "username": r[1], "email": r[2]} for r in rows]


@app.get("/crash")
def crash():
    # Erreur volontaire pour démontrer M2
    return 1 / 0