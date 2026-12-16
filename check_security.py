#!/usr/bin/env python3
"""Vérifie les mauvaises configurations. À lancer à la racine, application démarrée."""
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "http://localhost:8000"
WEAK = ("admin123", "postgres123", "changeme", "password")


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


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


def check_m5():
    config = json.loads(run("docker", "compose", "config", "--format", "json"))
    if config["services"]["db"].get("ports"):
        return False, "le port de la base est publié"
    return True, "base accessible seulement sur le réseau Docker"


# Ajouter ici check_m3, check_m4, check_m6
CHECKS = {"M1": check_m1, "M2": check_m2, "M5": check_m5}

failed = 0
for name, check in CHECKS.items():
    try:
        ok, message = check()
    except Exception as e:
        ok, message = False, f"test impossible : {e}"
    failed += not ok
    print(f"[{'OK' if ok else 'FAIL'}] {name} : {message}")
sys.exit(1 if failed else 0)
