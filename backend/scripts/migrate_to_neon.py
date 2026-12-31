"""
Create tables in Neon PostgreSQL and bulk-upsert all rows from backend/data/cognates.csv.

Usage:
  python -m backend.scripts.migrate_to_neon
"""
import csv
from pathlib import Path
from sqlalchemy.dialects.postgresql import insert

from backend.app.db import CognateRecord, SessionLocal, engine, init_db

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "cognates.csv"


def migrate() -> None:
    if engine is None or SessionLocal is None:
        raise RuntimeError("DATABASE_URL is not configured in backend/.env")

    print("Creating tables in Neon PostgreSQL...")
    init_db()

    with CSV_PATH.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    records = [
        {
            "id": r["id"],
            "sanskrit": r["sanskrit"],
            "prakrit": r["prakrit"],
            "apabhramsha": r["apabhramsha"],
            "old_marathi": r["oldMarathi"],
            "modern_marathi": r["modernMarathi"],
            "ipa": r["ipa"],
            "meaning": r["meaning"],
            "stratum": r["stratum"],
            "source": r["source"],
            "validation": r["validation"],
        }
        for r in rows
    ]

    with SessionLocal() as session:
        # Remove any stale rows no longer in cognates.csv so Neon stays 1:1 with CSV
        valid_ids = {r["id"] for r in records}
        existing_ids = {row[0] for row in session.query(CognateRecord.id).all()}
        stale_ids = list(existing_ids - valid_ids)
        for i in range(0, len(stale_ids), 500):
            session.query(CognateRecord).filter(CognateRecord.id.in_(stale_ids[i : i + 500])).delete(
                synchronize_session=False
            )

        # Batch upsert in chunks of 500
        for i in range(0, len(records), 500):
            chunk = records[i : i + 500]
            stmt = insert(CognateRecord).values(chunk)
            stmt = stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={
                    "sanskrit": stmt.excluded.sanskrit,
                    "prakrit": stmt.excluded.prakrit,
                    "apabhramsha": stmt.excluded.apabhramsha,
                    "old_marathi": stmt.excluded.old_marathi,
                    "modern_marathi": stmt.excluded.modern_marathi,
                    "ipa": stmt.excluded.ipa,
                    "meaning": stmt.excluded.meaning,
                    "stratum": stmt.excluded.stratum,
                    "source": stmt.excluded.source,
                    "validation": stmt.excluded.validation,
                },
            )
            session.execute(stmt)
        session.commit()
        count = session.query(CognateRecord).count()

    print(f"Successfully migrated {len(records)} rows. Total rows in Neon 'cognates' table: {count}")


if __name__ == "__main__":
    migrate()
