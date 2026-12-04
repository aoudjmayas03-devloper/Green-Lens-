"""Création d'un compte administrateur (pas d'inscription publique pour l'administration).

Usage : python -m app.cli create-admin --email admin@example.com
Le 2FA sera imposé à la première connexion (setup + enable avant tout accès admin).
"""
import argparse
import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import User
from app.db.session import get_engine


def create_admin(email: str, password: str, role: str = "admin") -> None:
    with Session(get_engine()) as db:
        email = email.strip().lower()
        if db.scalar(select(User).where(User.email == email)):
            raise SystemExit("Cet e-mail existe déjà.")
        db.add(User(email=email, password_hash=hash_password(password), role=role, language="fr"))
        db.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed-demo")
    sub.add_parser("purge")
    p = sub.add_parser("create-admin")
    p.add_argument("--email", required=True)
    p.add_argument("--role", default="admin", choices=["admin", "superadmin"])
    args = parser.parse_args()
    if args.cmd == "purge":
        from app.services.maintenance import purge_expired

        with Session(get_engine()) as db:
            print(purge_expired(db))
        return
    if args.cmd == "seed-demo":
        from app.seed_demo import seed

        print(f"{seed()} fiches de démonstration créées (brouillon).")
        return
    pw = getpass.getpass("Mot de passe (12+ caractères) : ")
    if len(pw) < 12 or pw != getpass.getpass("Confirmer : "):
        raise SystemExit("Mot de passe invalide ou différent.")
    create_admin(args.email, pw, args.role)
    print("Administrateur créé.")


if __name__ == "__main__":
    main()
