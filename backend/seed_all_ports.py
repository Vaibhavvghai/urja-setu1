import csv
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.models import DataSource

def seed_all_ports(csv_path: str):
    db = SessionLocal()
    try:
        print("Reading ports from CSV...")
        ports_to_insert = []
        existing_unlocodes = {p.unlocode for p in db.query(models.Port.unlocode).all()}
        processed_unlocodes = set()
        
        with open(csv_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_unlocode = row.get("UN/LOCODE", "")
                clean_unlocode = raw_unlocode.replace(" ", "").strip()
                
                # Check for valid 5-char UN/LOCODE
                if len(clean_unlocode) != 5:
                    continue
                    
                # Skip if already exists in DB or is duplicated in this CSV run
                if clean_unlocode in existing_unlocodes or clean_unlocode in processed_unlocodes:
                    continue
                    
                name = row.get("Main Port Name", "").strip() or "Unknown Port"
                country = row.get("Country Code", "").strip() or "Unknown Country"
                
                try:
                    lat = float(row.get("Latitude", 0))
                    lon = float(row.get("Longitude", 0))
                except ValueError:
                    continue
                
                port = models.Port(
                    name=name,
                    unlocode=clean_unlocode,
                    country=country,
                    lat=lat,
                    lon=lon,
                    is_chokepoint_adjacent=False,  # Default
                    data_source=DataSource.REAL
                )
                ports_to_insert.append(port)
                processed_unlocodes.add(clean_unlocode)
                
                # Bulk insert in batches of 500
                if len(ports_to_insert) >= 500:
                    db.bulk_save_objects(ports_to_insert)
                    db.commit()
                    print(f"Inserted {len(ports_to_insert)} ports...")
                    ports_to_insert = []
                    
            if ports_to_insert:
                db.bulk_save_objects(ports_to_insert)
                db.commit()
                print(f"Inserted final {len(ports_to_insert)} ports...")
                
        print(f"Completed! Seeded {len(processed_unlocodes)} new ports.")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding ports: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    dataset_csv = "/Users/blaze/.cache/kagglehub/datasets/mexwell/world-port-index/versions/2/UpdatedPub150.csv"
    seed_all_ports(dataset_csv)
