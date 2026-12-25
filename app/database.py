import os
import ssl
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()

# Drop the "?sslmode=..." part (pg8000 doesn't understand it) and pick the driver
url = os.environ["DATABASE_URL"].split("?")[0]
url = url.replace("postgresql://", "postgresql+pg8000://")

engine = create_engine(
    url,
    connect_args={"ssl_context": ssl.create_default_context()},  # encrypted connection
    pool_pre_ping=True,  # reconnect if Neon went to sleep
)
SessionLocal = sessionmaker(engine)

class Base(DeclarativeBase):
    pass