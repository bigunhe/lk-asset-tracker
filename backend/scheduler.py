import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from database import SessionLocal
import scraper

# The strict operational targets for the Colombo Stock Exchange (LKR time)
MARKET_TARGET_HOURS = {9, 10, 11, 12, 13, 14}

async def market_clock_loop():
    """
    Perpetual background daemon loop. Evaluates the true Sri Lankan clock 
    once every 60 seconds and fires the crawler precisely at market marks.
    """
    print("[SCHEDULER] Core automation clock loop spawned successfully.", flush=True)

    # Track the last hour we executed to prevent duplicate runs within the same 60-second window
    last_executed_hour = None

    while True:
        # 1. Enforce localized timezone awareness (Bypassing the Docker UTC trap)
        slst_time = datetime.now(ZoneInfo("Asia/Colombo"))
        
        current_weekday = slst_time.weekday()  # Monday = 0, Friday = 4, Sunday = 6
        current_hour = slst_time.hour
        current_minute = slst_time.minute

        # Gate 1: Check if it's a weekday (Monday to Friday)
        if current_weekday <= 4:
            
            # Gate 2: Evaluate if the current hour matches our target tracking milestones
            if current_hour in MARKET_TARGET_HOURS:
                
                # Special condition: At hour 9, we must only trigger exactly at 09:30 AM
                is_correct_time = True
                if current_hour == 9 and current_minute < 30:
                    is_correct_time = False

                # Gate 3: Structural execution lock check
                if is_correct_time and current_hour != last_executed_hour:
                    print(f"[SCHEDULER CONCURRENCY] Market mark hit at {slst_time.strftime('%Y-%m-%d %H:%M:%S')} SLST.", flush=True)
                    
                    # 2. Open an isolated, independent database pipeline block
                    db: Session = SessionLocal()
                    try:
                        # Invoke the crawler engine across the connection pool
                        scraper.fetch_and_sync_prices(db=db)
                        last_executed_hour = current_hour  # Lock the state machine for this hour
                    except Exception as e:
                        print(f"[SCHEDULER CRITICAL ERROR] Execution collapsed: {e}")
                    finally:
                        # Mandatorily close the connection to prevent Postgres port starvation
                        db.close()

        # Wake up exactly once a minute to re-evaluate the gates without wasting CPU cycles
        await asyncio.sleep(60)