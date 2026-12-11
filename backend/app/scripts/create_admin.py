"""Create or promote a moderator/admin account.

    python -m app.scripts.create_admin you@example.com --role admin
The password is read from the prompt (never from the command line or code).
"""
import argparse
import getpass

from sqlalchemy import select

import app.models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.models import User
from app.security.passwords import hash_password


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("email")
    ap.add_argument("--role", choices=["moderator", "admin"], default="admin")
    args = ap.parse_args()

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == args.email.lower()))
        if user:
            user.role = args.role
            print(f"Promoted existing user {user.email} to {args.role}")
        else:
            pw = getpass.getpass("Password (min 10 chars): ")
            if len(pw) < 10:
                raise SystemExit("Password too short")
            db.add(User(email=args.email.lower(), hashed_password=hash_password(pw), role=args.role))
            print(f"Created {args.role} {args.email}")
        db.commit()


if __name__ == "__main__":
    main()
