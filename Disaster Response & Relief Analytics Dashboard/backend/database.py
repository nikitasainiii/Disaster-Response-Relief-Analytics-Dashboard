import datetime
import os
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

load_dotenv()

# Supports both SQLite (local dev) and PostgreSQL (production).
# Set DATABASE_URL in your environment for production.
# Example PostgreSQL: postgresql://user:password@host:5432/dbname
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(os.path.dirname(os.path.abspath(__file__)), 'disaster_data.db')}")

# Heroku/Render may provide 'postgres://' which SQLAlchemy 1.4+ requires as 'postgresql://'
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# SQLite needs check_same_thread=False; PostgreSQL does not support that kwarg
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, index=True)  # USGS feature id
    type = Column(String, index=True)
    magnitude = Column(Float)
    severity_radius = Column(Float)  # Radius in km
    latitude = Column(Float)
    longitude = Column(Float)
    timestamp = Column(DateTime)
    location_description = Column(String)

class SafeZone(Base):
    __tablename__ = "safe_zones"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    latitude = Column(Float)
    longitude = Column(Float)
    calculated_at = Column(DateTime, default=datetime.datetime.utcnow)

# Create tables if they don't already exist
Base.metadata.create_all(bind=engine)
