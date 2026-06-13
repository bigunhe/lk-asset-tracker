from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base

app = FastAPI(title="LK Asset Tracker API")

# @app.get("/health")
# def health_check():
#     return {"status": "online", "database": "pending_connection"}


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

