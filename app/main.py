import datetime
import os

import jwt
import psycopg
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# M2 (version vulnérable) : DEBUG=true vient du .env
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
# M1 (version vulnérable) : mot de passe admin écrit en clair dans le code
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
# M6 (version vulnérable) : secret JWT faible
JWT_SECRET = os.getenv("JWT_SECRET", "changeme")

app = FastAPI(title="MiniApp", debug=DEBUG)

# M3 (version vulnérable) : CORS wildcard, tous les sites sont autorisés
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
    # M4 (version vulnérable) : cookie sans HttpOnly et sans Secure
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
            httponly=False,
            secure=False,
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