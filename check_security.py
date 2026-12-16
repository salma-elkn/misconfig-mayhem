#!/usr/bin/env python3
"""Vérifie les mauvaises configurations. À lancer à la racine, application démarrée."""
import base64
import hashlib
import hmac
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "http://localhost:8000"
WEAK = ("admin123", "postgres123", "changeme", "password")
EVIL_ORIGIN = "http://site-malveillant.com"



def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def admin_password():
    """Lit ADMIN_PASSWORD dans .env (valeur par défaut : admin123)."""
    try:
        for line in Path(".env").read_text().splitlines():
            if line.startswith("ADMIN_PASSWORD="):
                return line.split("=", 1)[1].strip()
    except FileNotFoundError:
        pass
    return "admin123"


def post_json(path, data):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return urllib.request.urlopen(req, timeout=5)



def check_m1():
    if run("git", "ls-files", ".env").strip():
        return False, ".env est suivi par Git"
    code = "".join(p.read_text() for p in Path("app").rglob("*.py"))
    env = Path(".env").read_text()
    if any(w in code or w in env for w in WEAK[:2]):
        return False, "mot de passe faible présent"
    return True, "aucun secret versionné ou codé en dur"


def check_m2():
    try:
        urllib.request.urlopen(f"{API}/crash", timeout=5)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        if "Traceback" in body:
            return False, "la stack trace est renvoyée au client"
        return True, "message d'erreur générique"
    return False, "/crash n'a pas produit d'erreur, test non concluant"


def check_m3():
    req = urllib.request.Request(f"{API}/health", headers={"Origin": EVIL_ORIGIN})
    resp = urllib.request.urlopen(req, timeout=5)
    allowed = resp.headers.get("access-control-allow-origin", "")
    if allowed == "*" or allowed == EVIL_ORIGIN:
        return False, f"CORS accepte une origine non fiable ({allowed})"
    return True, "CORS refuse les origines non fiables"


def check_m4():
    try:
        resp = post_json(
            "/session/login", {"username": "admin", "password": admin_password()}
        )
    except urllib.error.HTTPError as e:
        return False, f"test impossible : login refusé ({e.code})"
    cookies = resp.headers.get_all("Set-Cookie") or []
    if not cookies:
        return False, "aucun cookie de session reçu, test non concluant"
    for cookie in cookies:
        low = cookie.lower()
        if "httponly" not in low:
            return False, "cookie sans HttpOnly"
        if "secure" not in low:
            return False, "cookie sans Secure"
    return True, "cookie avec HttpOnly et Secure"


def check_m5():
    config = json.loads(run("docker", "compose", "config", "--format", "json"))
    if config["services"]["db"].get("ports"):
        return False, "le port de la base est publié"
    return True, "base accessible seulement sur le réseau Docker"


def check_m6():
    try:
        resp = post_json(
            "/admin/login", {"username": "admin", "password": admin_password()}
        )
    except urllib.error.HTTPError as e:
        return False, f"test impossible : login refusé ({e.code})"
    token = json.loads(resp.read())["access_token"]
    header, payload, signature = token.split(".")
    for secret in WEAK + ("secret",):
        expected = hmac.new(
            secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256
        ).digest()
        sig = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
        if hmac.compare_digest(expected, sig):
            return False, f"le secret JWT est faible ({secret})"
    return True, "le secret JWT résiste aux secrets faibles"

CHECKS = {
    "M1": check_m1,
    "M2": check_m2,
    "M3": check_m3,
    "M4": check_m4,
    "M5": check_m5,
    "M6": check_m6,
}

failed = 0
for name, check in CHECKS.items():
    try:
        ok, message = check()
    except Exception as e:
        ok, message = False, f"test impossible : {e}"
    failed += not ok
    print(f"[{'OK' if ok else 'FAIL'}] {name} : {message}")
sys.exit(1 if failed else 0)
