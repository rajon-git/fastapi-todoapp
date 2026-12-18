from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker, declarative_base

database_url = "postgresql://postgres.rkchemhjszpisqztkkjk:Rajon12ucb34@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres"

engine = create_engine(database_url)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

Base = declarative_base()
