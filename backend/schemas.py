from pydantic import BaseModel, Field, field_validator, ConfigDict  # <-- Added ConfigDict here
from decimal import Decimal
from datetime import datetime
from typing import List, Optional


# --- ASSET WATCHLIST SCHEMAS ---

# What the API expects from the frontend when a user adds a stock
class AssetCreate(BaseModel):
    ticker: str = Field(..., min_length=2, max_length=10, description="The unique stock ticker symbol, e.g., JKH")
    
    # Automated Normalization Worker
    @field_validator("ticker")
    @classmethod
    def force_uppercase_ticker(cls, value: str) -> str:
        return value.strip().upper() # Removes accidental spaces and locks uppercase
  

# What the API sends back to the frontend when displaying tracked stocks
class AssetOut(BaseModel):
    id: int
    directory_id: int
    ticker: str
    company_name: str

    # Pydantic V2 Standard: Informs the engine to read raw SQLAlchemy ORM object attributes
    model_config = ConfigDict(from_attributes=True)


# --- PRICE SNAPSHOT SCHEMAS (Your Tracking Metric) ---

class PriceSnapshotOut(BaseModel):
    id: int
    asset_id: int
    market_price: Decimal
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# --- PORTFOLIO TRANSACTION SCHEMAS ---

class TransactionCreate(BaseModel):
    transaction_type: str = Field(..., description="Must be either BUY or SELL")
    quantity: int = Field(..., gt=0, description="Quantity must be greater than zero")
    price: Decimal = Field(..., gt=0, description="Price per share must be positive")


class TransactionOut(BaseModel):
    id: int
    asset_id: int
    transaction_type: str
    quantity: int
    price: Decimal
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# --- CONSOLIDATED PORTFOLIO SUMMARY SCHEMAS ---

class PortfolioTotals(BaseModel):
    total_cost: Decimal
    current_value: Decimal
    unrealized_pl: Decimal
    return_percentage: Decimal

class HoldingItem(BaseModel):
    asset_id: int
    ticker: str
    company_name: str
    quantity: int
    average_cost: Decimal
    current_price: Decimal
    total_cost: Decimal
    current_value: Decimal
    unrealized_pl: Decimal
    return_percentage: Decimal

# The Master Container that represents your entire final dashboard payload
class PortfolioSummaryOut(BaseModel):
    totals: PortfolioTotals
    holdings: List[HoldingItem]