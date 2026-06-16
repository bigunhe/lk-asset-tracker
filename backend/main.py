import time
import asyncio
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from database import SessionLocal, engine, Base
import models
import schemas
import crud
import scraper
from seed import seed_cse_directory
from scheduler import market_clock_loop


# --- DEFENSIVE STARTUP RESILIENCE LOOP ---
print("[STARTUP] Checking database connection gate...")
max_retries = 5
while max_retries > 0:
    try:
        with engine.connect() as connection:
            print("[STARTUP] Connection established! PostgreSQL is fully awake.")
            break
    except OperationalError:
        max_retries -= 1
        print(f"[STARTUP WARNING] Database port closed. Retrying in 2 seconds... ({max_retries} attempts left)")
        time.sleep(2)
else:
    print("[CRITICAL] Database connection timed out. Aborting boot sequence.")
    raise RuntimeError("Could not connect to database container.")



# Instruct SQLAlchemy to match your models against the live database container
# If the tables ("assets", "transactions", "price_snapshots") do not exist, it builds them instantly.
Base.metadata.create_all(bind=engine)


# Open a temporary single-use session to execute initialization queries
startup_db = SessionLocal()
try:
    seed_cse_directory(startup_db)
finally:
    startup_db.close() # Instantly release connection block back to pool


app = FastAPI(title="LK Asset Tracker API")


# --- CORE BACKGROUND AUTOMATION HOOK ---
@app.on_event("startup")
async def start_background_scheduler():
    """
    Fires on application boot. Registers the infinite market clock loop
    directly onto Uvicorn's active async event loop without blocking port 8000.
    """
    asyncio.create_task(market_clock_loop())
# ----------------------------------------


# The Database Lifecycle Gatekeeper
def get_db():
    db = SessionLocal() # 1. Spawn a fresh session from the global pool factory
    try:
        yield db        # 2. Hand the session over to whatever API route requested it
    finally:
        db.close()      # 3. GUARANTEE: This block runs even if the API route violently crashes



# --- LIVE REST ROUTE GATEWAYS ---

@app.post("/assets", response_model=schemas.AssetOut, status_code=status.HTTP_201_CREATED) 
def add_to_watchlist(asset_in: schemas.AssetCreate, db: Session = Depends(get_db)):
  """
    Catch a raw ticker input from the user, pass it through Pydantic normalization,
    verify its legitimacy against the CSE Directory, and mount it to the watchlist.
  """
  return crud.create_watchlist_asset(db=db, asset_in=asset_in)


@app.get("/assets", response_model=list[schemas.AssetOut])
def view_watchlist(db: Session = Depends(get_db)):
    """
    Fetch and return every hand-picked stock active on the user's tracking board.
    """
    return crud.get_watchlist_assets(db=db)


@app.delete("/assets/{ticker}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(ticker: str, db: Session = Depends(get_db)):
    """
    Locate an active tracked asset by its ticker name string, erase it from existence,
    and automatically drop all cascading historical records associated with it.
    """
    deleted = crud.delete_watchlist_asset(db=db, ticker=ticker)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset '{ticker}' does not exist on your watchlist."
        )
    # Returning nothing combined with status 204 tells the browser the deletion was absolute.
    return


@app.get("/assets/{ticker}/prices", response_model=list[schemas.PriceSnapshotOut])
def view_asset_price_history(ticker: str, db: Session = Depends(get_db)):
    """
    Stream out a chronologically sorted time-series array of 5x-a-day price points
    for a specific ticker so the frontend React charts can render seamlessly.
    """
    return crud.get_asset_price_history(db=db, ticker=ticker)


@app.post("/tasks/force-price-update")
def force_price_synchronization(db: Session = Depends(get_db)):
    """
    Developer Manual Override Endpoint. Forces the backend to run an immediate
    network scrape sequence to test the connection and populate snapshots instantly.
    """
    result = scraper.fetch_and_sync_prices(db=db)
    return {"message": "Scraper task executed manually", "result": result}


# A Live Route Example (Application layer)
@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    # Your endpoint now holds a fully active, isolated database connection named 'db'
    return {"status": "online", "database": "connected_to_pool"}
