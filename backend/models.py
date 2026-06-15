import datetime
from decimal import Decimal
from sqlalchemy import ForeignKey, String, Numeric, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

class CseDirectory(Base):
    __tablename__ = "cse_directory"

    id: Mapped[int] = mapped_column(primary_key=True)

    # The absolute master unique index constraint for validation lookup
    ticker: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(100))

    # Link pointing down to the personal assets tracking this profile
    tracked_assets: Mapped[list["Asset"]] = relationship(back_populates="directory")

class Asset(Base):
    __tablename__ = "assets" # Explictly names the physical table inside PostgreSQL

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Mapped[int] tells Python this is an integer. 
    # mapped_column(primary_key=True) tells SQL this is the unique identifier for each row.
    directory_id: Mapped[int] = mapped_column(
        ForeignKey("cse_directory.id", ondelete="RESTRICT"), nullable=False
    )
    
    # String(10) limits the column to 10 characters maximum.
    # unique=True prevents duplicate tickers (e.g., you cannot have two 'SAMP' rows).
    # index=True tells SQL to build an index tree, making lookups lightning fast.
    ticker: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(100))

    # Link back to the master directory record profile in Python memory
    directory: Mapped["CseDirectory"] = relationship(back_populates="tracked_assets")
    
    # This lets you type `asset.transactions` in Python to get a list of all buy/sell logs.
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    
    # This lets you type `asset.price_snapshots` to get your historical 5x-a-day price logs.
    price_snapshots: Mapped[list["PriceSnapshot"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )

class Transaction(Base):
    __tablename__ = "transactions"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    # ForeignKey connects this column to the 'id' column inside the 'assets' table.
    # ondelete="CASCADE" ensures if an asset is deleted, its transaction logs vanish automatically.
    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False
    )
    
    transaction_type: Mapped[str] = mapped_column(String(10)) # Stores the string "BUY" or "SELL"
    quantity: Mapped[int] = mapped_column(nullable=False)     # Whole numbers only
    
    # Numeric(10, 2) means 10 digits total allowed, with exactly 2 digits after the decimal point.
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    
    # DateTime stores date + hour/minute/second timestamp.
    # default=datetime.datetime.utcnow automatically stamps the exact time the row is created.
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.utcnow
    )
    
    # Links this individual transaction back to its parent Asset object in Python memory.
    asset: Mapped["Asset"] = relationship(back_populates="transactions")


class PriceSnapshot(Base):
    __tablename__ = "price_snapshots"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Points back to the master asset ID
    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False
    )
    
    # The actual market price of the stock at the exact second of the snapshot
    market_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    
    # Captures the precise time of the snapshot to track intra-day intervals
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.utcnow, index=True
    )
    
    # Mirror connection linking back to the parent Asset object
    asset: Mapped["Asset"] = relationship(back_populates="price_snapshots")