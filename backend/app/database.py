# database connection and SQLAlchemy setup
from collections.abc import Generator
from os import getenv

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = getenv("DATABASE_URL", "sqlite:///./interviewace.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
	pass


def get_db() -> Generator[Session, None, None]:
	with SessionLocal() as session:
		yield session


def create_tables() -> None:
	from . import models

	Base.metadata.create_all(bind=engine)
	resume_columns = {column["name"] for column in inspect(engine).get_columns("resumes")}
	if "original_filename" not in resume_columns:
		with engine.begin() as connection:
			connection.execute(text("ALTER TABLE resumes ADD COLUMN original_filename VARCHAR(255)"))
	if "is_active" in resume_columns:
		with engine.begin() as connection:
			connection.execute(text("DROP INDEX IF EXISTS ix_resumes_user_active"))
			connection.execute(text("ALTER TABLE resumes DROP COLUMN is_active"))
	interview_columns = {column["name"] for column in inspect(engine).get_columns("interviews")}
	missing_columns = {
		"interview_type": "VARCHAR(20) NOT NULL DEFAULT 'mixed'",
		"num_questions": "INTEGER NOT NULL DEFAULT 5",
		"difficulty": "VARCHAR(20) NOT NULL DEFAULT 'medium'",
	}
	with engine.begin() as connection:
		for column_name, column_definition in missing_columns.items():
			if column_name not in interview_columns:
				connection.execute(text(f"ALTER TABLE interviews ADD COLUMN {column_name} {column_definition}"))

