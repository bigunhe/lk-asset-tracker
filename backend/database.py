import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 1. Fetch the Database URL injected dynamically by Docker Compose
DATABASE_URL = os.getenv("DATABASE_URL")

# 2. Initialize the Global Engine (The Connection Pool Factory)
engine = create_engine(
    DATABASE_URL, 
    pool_size=5,          # Maintain 5 open connections in RAM
    max_overflow=10       # Allow up to 10 extra temporary connections during traffic spikes
)

# 3. Create a Custom Session Factory 
# autocommit=False prevents changes from saving automatically without an explicit session.commit()
# autoflush=False forces code to verify data states before pushing to the database pool
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. Construct the Architectural Base Class for Table Models
Base = declarative_base()