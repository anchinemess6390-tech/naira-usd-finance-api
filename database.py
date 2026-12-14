import os
os.environ["SQLALCHEMY_DISABLE_CEXT"] = "1"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Where the SQLite database file will live on your computer
SQLALCHEMY_DATABASE_URL = "sqlite:///./finance.db"

# 2. The "engine" that connects python to the database file
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# 3. A factory that creates temporary "sessions" (conversations) with the database
Sessionlacal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 4. Helper function opens a DB connection for each API request, then safely closes it
def get_db():
    db = Sessionlacal()
    try:
        yield db
    finally:
        db.close