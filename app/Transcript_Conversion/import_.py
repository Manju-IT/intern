import json
from datetime import datetime
from pathlib import Path

import psycopg2

SOURCE = Path(__file__).resolve().parents[1] / "new_transcripts.json"
DB_DSN = "postgresql://postgres:123@localhost/analytics-service-syn"


def main():
    if not SOURCE.exists():
        print(f"Source file not found: {SOURCE}")
        return

    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    print(f"Loaded {len(data)} calls from {SOURCE}")

    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
    except Exception as e:
        print(f"DB connection failed: {e}")
        return

    inserted = 0

    for call in data:
        try:
            cur.execute(
                """
                INSERT INTO public.call_transcripts (
                    id,
                    call_record_id,
                    transcript,
                    created_at
                )
                VALUES (%s, %s, %s::json, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    call.get("id"),
                    call.get("call_record_id"),
                    json.dumps(call.get("call_transcript", [])),
                    datetime.utcnow(),
                ),
            )

            inserted += cur.rowcount

        except Exception as e:
            print(f"Error inserting call_id {call.get('id')}: {e}")
            conn.rollback()

    conn.commit()

    print(f"Inserted {inserted} records into call_transcripts")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
