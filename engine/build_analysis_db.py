"""Construye un SQLite pequeño para sql.js / análisis local (sin redistribuir Medium completo)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "frontend" / "public" / "data" / "analysis.sqlite"
CORPUS = ROOT.parent / "quipus" / "medium" / "quipus.sqlite"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    db = sqlite3.connect(OUT)
    db.execute(
        """
        CREATE TABLE ranking (
          rank INTEGER, quipu_id TEXT, alias TEXT, adjusted REAL,
          block_share REAL, relation_score REAL, genre_score REAL,
          specificity_p REAL, order_perm_p REAL
        )
        """
    )
    db.execute(
        """
        CREATE TABLE block_hits (
          quipu_id TEXT, block TEXT, found TEXT, missing TEXT, share REAL
        )
        """
    )
    db.execute(
        """
        CREATE TABLE controls (
          key TEXT PRIMARY KEY, value TEXT
        )
        """
    )

    ranking = json.loads((RESULTS / "ranking.json").read_text(encoding="utf-8"))
    for i, a in enumerate(ranking.get("ranking") or [], 1):
        db.execute(
            "INSERT INTO ranking VALUES (?,?,?,?,?,?,?,?,?)",
            (
                i,
                a.get("quipu_id"),
                a.get("alias"),
                a.get("adjusted", a.get("total_score")),
                a.get("block_share"),
                a.get("relation_score"),
                a.get("genre_score"),
                a.get("specificity_p"),
                a.get("order_perm_p"),
            ),
        )
        for b in a.get("block_detail") or []:
            db.execute(
                "INSERT INTO block_hits VALUES (?,?,?,?,?)",
                (
                    a.get("quipu_id"),
                    b.get("block"),
                    json.dumps(b.get("found") or []),
                    json.dumps(b.get("missing") or []),
                    b.get("share"),
                ),
            )

    cc = ranking.get("corpus_controls") or {}
    for k, v in cc.items():
        db.execute("INSERT INTO controls VALUES (?,?)", (k, json.dumps(v)))
    db.execute("INSERT INTO controls VALUES (?,?)", ("reading", ranking.get("reading") or ""))
    db.execute(
        "INSERT INTO controls VALUES (?,?)",
        ("conclusion", ranking.get("conclusion") or ""),
    )

    # Sample L1 cords for top candidates from Medium (read-only source)
    if CORPUS.exists():
        db.execute(
            """
            CREATE TABLE cord_sample (
              quipu_id TEXT, recorded_order INTEGER, total_value INTEGER,
              color_pattern TEXT, value_status TEXT, group_spacing_cm REAL
            )
            """
        )
        src = sqlite3.connect(f"file:{CORPUS}?mode=ro", uri=True)
        ids = [a.get("quipu_id") for a in ranking.get("ranking") or []]
        for qid in ids:
            rows = src.execute(
                """
                SELECT quipu_id, recorded_order, total_value, color_pattern,
                       value_status, group_spacing_cm
                FROM cord
                WHERE quipu_id=? AND okr_level=1
                ORDER BY recorded_order
                """,
                (qid,),
            ).fetchall()
            db.executemany("INSERT INTO cord_sample VALUES (?,?,?,?,?,?)", rows)
        src.close()

    db.commit()
    db.close()
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
