import sys
import os
import uuid
import secrets
import bcrypt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent to path to support running directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.db import models
from backend.config import settings


def seed_engine(engine, label="Database"):
    print(f"[*] Checking database: {label} ...")
    try:
        models.Base.metadata.create_all(bind=engine)
    except Exception as e:
        print(f"  [!] Failed to check/create tables: {e}")
        return

    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        existing = db.query(models.User).filter(models.User.username == "admin").first()
        env_password = os.getenv("ADMIN_PASSWORD")
        if existing:
            # Never silently reset an existing admin password to a default.
            if not existing.email or "@corvus.local" in existing.email:
                existing.email = "admin@corvus.com"
                db.commit()
            print(f"  [+] Admin user already exists in {label}; password left unchanged.")
            return

        password = env_password or secrets.token_urlsafe(12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode('utf-8')
        admin = models.User(
            id=str(uuid.uuid4()),
            username="admin",
            email=os.getenv("ADMIN_EMAIL", "admin@corvus.com"),
            first_name="Admin",
            last_name="Corvus",
            hashed_password=hashed
        )
        db.add(admin)
        db.commit()
        if env_password:
            print(f"  [+] Admin user seeded in {label} (password from ADMIN_PASSWORD).")
        else:
            print(f"  [+] Admin user seeded in {label} with generated one-time password: {password}")
            print("      Set ADMIN_PASSWORD in .env to choose your own password on first seed.")
    except Exception as e:
        print(f"  [!] Error seeding {label}: {e}")
    finally:
        db.close()


def main():
    # 1. Primary DB from settings/env (PostgreSQL in Docker / configured DB)
    if settings.DATABASE_URL:
        from backend.db.database import engine
        seed_engine(engine, label=f"Configured DATABASE_URL ({settings.DATABASE_URL.split('@')[-1]})")

    # 2. Local SQLite fallback files if present
    db_files = ["corvus_red.db", "corvus_v3.db", "corvus.db"]
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for db_file in db_files:
        db_path = os.path.join(root_dir, db_file)
        if os.path.isfile(db_path):
            engine = create_engine(f"sqlite:///{db_path}")
            seed_engine(engine, label=db_file)


if __name__ == "__main__":
    main()
