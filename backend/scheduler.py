import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from database import SessionLocal
import scraper

# The strict operational targets for the Colombo Stock Exchange (SLST time)
# This captures the opening bell, mid-day ticks, and the vital 14:30 market close rush
TARGET_MARKET_TIMESTAMPS = ["09:30", "10:30", "11:30", "12:30", "13:30", "14:30"]

async def market_clock_loop():
    """
    Perpetual background daemon loop. Evaluates explicit SLST time strings
    against market targets. Enclosed in a master safety envelope to prevent silent death.
    """
    print("[SCHEDULER] Core automation clock loop spawned successfully.", flush=True)

    # String state lock to prevent duplicate runs inside the same minute window
    last_executed_slot = None

    while True:
        try:
            # 1. Enforce localized timezone awareness
            slst_time = datetime.now(ZoneInfo("Asia/Colombo"))
            current_weekday = slst_time.weekday()    # Monday = 0, Friday = 4, Sunday = 6
            time_str = slst_time.strftime("%H:%M")   # Formats time to explicit string: "10:30"

            # Gate 1: Check if it's an active market day (Monday through Friday)
            if current_weekday <= 4:
                
                # Gate 2: Check if our current time string matches a milestone target string
                if time_str in TARGET_MARKET_TIMESTAMPS:
                    
                    # Gate 3: Structural execution lock check
                    if time_str != last_executed_slot:
                        print(f"[SCHEDULER CONCURRENCY] Target market milestone hit at {time_str} SLST.", flush=True)
                        
                        # 2. Instantiate isolated connection pool safely inside the protected perimeter
                        db: Session = SessionLocal()
                        try:
                            scraper.fetch_and_sync_prices(db=db)
                            last_executed_slot = time_str  # Lock this explicit string slot (e.g., "10:30")
                        finally:
                            db.close()  # Mandatorily close connection to prevent Postgres starvation

        except Exception as e:
            # THE SAFETY ENVELOPE: Any crash anywhere inside the loop flows straight down here
            # The error is caught, printed, and the loop is forced to stay alive
            print(f"[SCHEDULER CRITICAL RECOVERY] Background loop errored: {e}. Healing thread...", flush=True)

        # Pulse every 30 seconds to evaluate the clock twice inside our target minute window
        await asyncio.sleep(30)