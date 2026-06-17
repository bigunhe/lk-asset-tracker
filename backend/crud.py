from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
import models
import schemas

# --- WATCHLIST ASSET OPERATIONS (CRUD) ---

def create_watchlist_asset(db: Session, asset_in: schemas.AssetCreate):

  # Step 1: Query the master validation firewall directory first
  master_reference = db.query(models.CseDirectory).filter(
    models.CseDirectory.ticker == asset_in.ticker
  ).first()

  # Step 2: If the ticker is completely fake, drop the request immediately
  if not master_reference:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=f"Ticker symbol '{asset_in.ticker}' is not a valid listed stock on the CSE."
    )

  # Step 3: Check if the user is already tracking this stock in their personal watchlist
  existing_tracked_asset = db.query(models.Asset).filter(
      models.Asset.ticker == asset_in.ticker
  ).first()

  if existing_tracked_asset:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=f"Stock '{asset_in.ticker}' is already active on your watchlist."
    )
  
  # Step 4: Map the data into the physical Asset storage blueprint
  db_asset = models.Asset(
        directory_id=master_reference.id, # Link straight to parent ID
        ticker=master_reference.ticker,
        company_name=master_reference.company_name # Auto-pull the official name
  )

  try:
        db.add(db_asset)     # Stage the transaction row
        db.commit()          # Flush to hard disk
        db.refresh(db_asset) # Reload the object to capture its newly generated auto-incremented ID
        return db_asset
  except IntegrityError:
        db.rollback()        # Defensively clean RAM staging if a race condition occurs
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database conflict occurred while saving the asset."
        )

def get_watchlist_assets(db: Session):
    # Returns only the lean list of hand-picked stocks the user wants to follow
    return db.query(models.Asset).all()


# --- PRICE SNAPSHOT OPERATIONS (Your 5x-A-Day Target Metric) ---

def create_price_snapshot(db: Session, asset_id: int, current_price: float):
    # Inserts an intra-day price point captured by our background tracking worker
    db_snapshot = models.PriceSnapshot(
        asset_id=asset_id,
        market_price=current_price
    )
    db.add(db_snapshot)
    db.commit()
    db.refresh(db_snapshot)
    return db_snapshot


# --- DELETE AN ASSET FROM WATCHLIST ---

def delete_watchlist_asset(db: Session, ticker: str) -> bool:
  # 1. Target Identification & Presence Verification
  # Search for the asset by its clean, uppercase ticker symbol
  db_asset = db.query(models.Asset).filter(models.Asset.ticker == ticker.upper()).first()

  if not db_asset:
    return False # Hand a red light to the router (will trigger a 404)

  # 2. Physical Removal
  db.delete(db_asset)

  # 3. State Flush
  # Because we set up ondelete="CASCADE" in models.py, committing this execution 
  # tells PostgreSQL to automatically sweep and wipe out all connected transactions 
  # and 5x-a-day price snapshots for this asset instantly.
  db.commit() 
  return True # Hand a green light to the router (will trigger a 204 No Content)


# --- GET ASSET PRICE LIST HISTORY ---

def get_asset_price_history(db: Session, ticker: str):
    # 1. Look up the asset wrapper
    asset = db.query(models.Asset).filter(models.Asset.ticker == ticker.upper()).first()
    if not asset:
        raise HTTPException(
            status_code=404,
            detail=f"Asset '{ticker}' is not found in your watchlist."
        )
        
    # 2. Query the snapshots table directly, filtering by asset_id 
    # and forcing Postgres to stream them out chronologically using the indexed timestamp
    return db.query(models.PriceSnapshot).filter(
        models.PriceSnapshot.asset_id == asset.id
    ).order_by(models.PriceSnapshot.timestamp.asc()).all()


def create_asset_transaction(db: Session, ticker: str, transaction_in: schemas.TransactionCreate):
  
  # Step A & B: Normalize input and query the master asset watchlist
  asset = db.query(models.Asset).filter(models.Asset.ticker == ticker.upper()).first()

  if not asset:
    return None  # Triggers a clean 404 handler inside main.py

  # Step C: Map Pydantic validation fields directly into the SQLAlchemy Model Blueprint
  db_transaction = models.Transaction(
    asset_id=asset.id,
    transaction_type=transaction_in.transaction_type.upper(), # Force standard "BUY"/"SELL" casing
    quantity=transaction_in.quantity,
    price=transaction_in.price
  )
  
  # Step D: Commit the staged transaction records firmly to the PostgreSQL volume tracks
  db.add(db_transaction)
  db.commit()
  db.refresh(db_transaction)

  # Step E: Return the live persistent ORM object instance
  return db_transaction


def get_all_transactions_ordered(db: Session):
  """
    Queries the transaction table and forces a strict chronological sort 
    from oldest to newest to ensure moving-average formulas compute accurately.
  """
  return db.query(models.Transaction).order_by(models.Transaction.timestamp.asc()).all()


def get_latest_price_snapshots_map(db: Session) -> dict:
    """
    Queries the price history and builds a fast-lookup dictionary
    mapping { asset_id: latest_market_price } for the calculation engine.
    """
    # Fetch all tracked assets
    assets = db.query(models.Asset).all()
    prices_map = {}
    
    for asset in assets:
        # Grab the absolute latest snapshot record for this specific asset id
        latest_snap = db.query(models.PriceSnapshot)\
                        .filter(models.PriceSnapshot.asset_id == asset.id)\
                        .order_by(models.PriceSnapshot.timestamp.desc())\
                        .first()
        if latest_snap:
            prices_map[asset.id] = latest_snap.market_price
            
    return prices_map