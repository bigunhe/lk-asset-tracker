import json
import os
from sqlalchemy.orm import Session
from models import CseDirectory

def seed_cse_directory(db: Session):
  # 1. Row Counter: Guard check to see if data is already initialized
  if db.query(CseDirectory).first() is not None:
    print("[SEED INFO] cse_directory table already populated. Skipping initialization.")
    return

  # 2. Resolve the file location path dynamically
  current_dir = os.path.dirname(os.path.abspath(__file__))
  json_path = os.path.join(current_dir, "cse_seed.json")

  print(f"[SEED ACTION] Populating cse_directory from {json_path}...")

  with open(json_path, "r") as file:
        companies = json.load(file)
        
        for item in companies:
            # 3. Instantiate an isolated object record row
            db_company = CseDirectory(
                ticker=item["ticker"].upper(),
                company_name=item["company_name"]
            )
            db.add(db_company) # Stage inside transaction scratchpad
            
        # 4. Flush entire array to database disk in a single batch query
        db.commit()
  print("[SEED SUCCESS] Master reference data successfully locked into Postgres.")