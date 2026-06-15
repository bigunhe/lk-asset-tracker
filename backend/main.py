from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
import models
from seed import seed_cse_directory

# Instruct SQLAlchemy to match your models against the live database container
# If the tables ("assets", "transactions", "price_snapshots") do not exist, it builds them instantly.
Base.metadata.create_all(bind=engine)


# 2. Open a temporary single-use session to execute initialization queries
startup_db = SessionLocal()
try:
    seed_cse_directory(startup_db)
finally:
    startup_db.close() # Instantly release connection block back to pool


app = FastAPI(title="LK Asset Tracker API")

# The Database Lifecycle Gatekeeper
def get_db():
    db = SessionLocal() # 1. Spawn a fresh session from the global pool factory
    try:
        yield db        # 2. Hand the session over to whatever API route requested it
    finally:
        db.close()      # 3. GUARANTEE: This block runs even if the API route violently crashes


# A Live Route Example (Application layer)
@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    # Your endpoint now holds a fully active, isolated database connection named 'db'
    return {"status": "online", "database": "connected_to_pool"}

