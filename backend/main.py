from fastapi import FastAPI

app = FastAPI(title="LK Asset Tracker API")

@app.get("/health")
def health_check():
    return {"status": "online", "database": "pending_connection"}