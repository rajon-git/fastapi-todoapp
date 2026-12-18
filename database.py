from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker, declarative_base

database_url = "sqlite:///./todosapp.db"

engine = create_engine(database_url)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

Base = declarative_base()
