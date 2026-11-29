"""
Firma Huánuco × Kryvanta — scan híbrido.

Combina:
  A) Modelo oficial de bloques (Kryvanta huanuco.json v0.2): presencia de valores
     800/700/1500/500/2000 y 800/580/1380/500/1880 + relaciones de suma + señuelos.
  B) Firma de género estructural (Firma Huánuco): partición dual, pares, color, etc.
  C) Controles: permutación de orden + especificidad frente a 200 señuelos.

Una coincidencia NO es un desciframiento.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any, Optional

import numpy as np

from signature import (
    CORPUS_DB,
    HUANUCO_DB,
    RESULTS_DIR,
    ROOT,
    assess_quipu,
    connect,
    load_huanuco_model,
    load_l1_cords,
    load_quipu_inventory,
    permutation_test,
)

MODEL_PATH = ROOT / "models" / "huanuco.json"
SEED = 1549
N_DECOYS = 200
N_PERM = 200
RELATION_WINDOW = 12


def load_reference_model() -> dict[str, Any]:
    return json.loads(MODEL_PATH.read_text(encoding="utf-8"))


def block_value_sets(model: dict[str, Any]) -> list[list[int]]:
    """Unique values per block from arithmetic relations."""
    out: list[list[int]] = []
    for b in model["structure"]["blocks"]:
        vals: list[int] = []
        for rel in b["relations"]:
            for v in [*rel["operands"], rel["result"]]:
                if v not in vals:
                    vals.append(int(v))
        out.append(vals)
    return out


def block_relations(model: dict[str, Any]) -> list[dict[str, Any]]:
    rels = []
    for b in model["structure"]["blocks"]:
        for rel in b["relations"]:
            rels.append(
                {
                    "block": b["id"],
                    "operands": [int(x) for x in rel["operands"]],
                    "result": int(rel["result"]),
                }
            )
    return rels


def _trailing_zeros(v: int) -> int:
    z = 0
    while v and v % 10 == 0 and z < 2:
        v //= 10
        z += 1
    return z


def decoy_blocks(
    official: list[list[int]],
    relations_by_block: list[list[dict]],
    rng: np.random.Generator,
) -> list[list[int]]:
    """Señuelos con la misma forma aritmética y redondeo (método Kryvanta E07)."""
    forbidden = {v for b in official for v in b}
    mapping: dict[int, int] = {}
    results = {r["result"] for block in relations_by_block for r in block}

    def sub(v: int) -> int:
        if v not in mapping:
            step = 10 ** _trailing_zeros(v)
            lo, hi = int(0.5 * v) // step, int(1.5 * v) // step
            while True:
                cand = int(rng.integers(lo, hi + 1)) * step
                if cand > 0 and cand not in forbidden and cand not in mapping.values():
                    mapping[v] = cand
                    break
        return mapping[v]

    out: list[list[int]] = []
    for bi, rels in enumerate(relations_by_block):
        local: dict[int, int] = {}
        vals: list[int] = []
        expected = len(official[bi])
        for rel in rels:
            ops = [local[o] if o in results else sub(o) for o in rel["operands"]]
            res = sum(ops)
            local[rel["result"]] = res
            for v in [*ops, res]:
                if v not in vals:
                    vals.append(v)
        if len(vals) != expected or forbidden & set(vals):
            return decoy_blocks(official, relations_by_block, rng)
        out.append(vals)
    return out


def block_share(blocks: list[list[int]], present: set[int]) -> float:
    return float(np.mean([sum(v in present for v in b) / len(b) for b in blocks]))


def relation_hits(
    present_orders: list[tuple[int, int]],
    relations: list[dict[str, Any]],
    window: int = RELATION_WINDOW,
) -> dict[str, Any]:
    """
    present_orders: list of (order, value) for usable L1 cords in order.
    A relation hits if all three values appear and at least one placement
    of the three falls within `window` ordinal span (Kryvanta-style proximity).
    """
    by_val: dict[int, list[int]] = {}
    for order, val in present_orders:
        by_val.setdefault(val, []).append(order)

    hits = []
    for rel in relations:
        need = [*rel["operands"], rel["result"]]
        if any(v not in by_val for v in need):
            continue
        # search if there exist positions within window
        positions = [by_val[v] for v in need]
        found = False
        # brute small cartesian
        from itertools import product

        for combo in product(*positions):
            if max(combo) - min(combo) <= window:
                found = True
                break
        if found:
            hits.append({**rel, "span_ok": True})
    return {
        "hit_count": len(hits),
        "hit_total": len(relations),
        "score": len(hits) / len(relations) if relations else 0.0,
        "hits": hits,
    }


def present_values(cords) -> set[int]:
    return {c.usable_value for c in cords if c.usable_value is not None}


def present_orders(cords) -> list[tuple[int, int]]:
    out = []
    for c in cords:
        if c.usable_value is not None and c.recorded_order is not None:
            out.append((int(c.recorded_order), int(c.usable_value)))
    return out


def assess_hybrid(
    quipu_id: str,
    cords,
    alias: Optional[str],
    museum: Optional[str],
    official_blocks: list[list[int]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    genre = assess_quipu(quipu_id, cords, alias=alias, museum=museum)
    present = present_values(cords)
    share = block_share(official_blocks, present)
    rel = relation_hits(present_orders(cords), relations)

    # Valores de bloque presentes (detalle)
    block_detail = []
    for i, bvals in enumerate(official_blocks):
        found = sorted(v for v in bvals if v in present)
        missing = sorted(v for v in bvals if v not in present)
        block_detail.append(
            {
                "block": "estatal" if i == 0 else "local",
                "values": bvals,
                "found": found,
                "missing": missing,
                "share": len(found) / len(bvals) if bvals else 0.0,
            }
        )

    # Score compuesto (pesos alineados a Kryvanta expectations + género)
    # block_values 0.50, block_relations 0.30, genre 0.20
    adjusted = 0.50 * share + 0.30 * rel["score"] + 0.20 * genre.total_score

    return {
        "quipu_id": quipu_id,
        "alias": alias,
        "museum": museum,
        "n_l1": genre.n_l1,
        "n_usable": genre.n_usable,
        "block_share": round(share, 4),
        "relation_score": round(rel["score"], 4),
        "genre_score": genre.total_score,
        "adjusted": round(adjusted, 4),
        "block_detail": block_detail,
        "relations": rel,
        "genre": genre.to_dict(),
        "top_partition": genre.top_partition,
        "present_block_values": sorted(v for b in official_blocks for v in b if v in present),
    }


def run_hybrid(
    top_k: int = 5,
    n_decoys: int = N_DECOYS,
    n_perm: int = N_PERM,
    seed: int = SEED,
    limit: Optional[int] = None,
) -> dict[str, Any]:
    model = load_reference_model()
    official = block_value_sets(model)
    relations = block_relations(model)
    rels_by_block = []
    for b in model["structure"]["blocks"]:
        rels_by_block.append(
            [
                {"operands": [int(x) for x in r["operands"]], "result": int(r["result"])}
                for r in b["relations"]
            ]
        )

    conn = connect(CORPUS_DB)
    inventory = {r["quipu_id"]: r for r in load_quipu_inventory(conn)}
    ids = [
        r["quipu_id"]
        for r in conn.execute(
            """
            SELECT quipu_id, COUNT(*) AS n
            FROM cord
            WHERE okr_level=1 AND recorded_order IS NOT NULL
            GROUP BY quipu_id
            HAVING n >= 5
            ORDER BY quipu_id
            """
        )
    ]
    if limit:
        ids = ids[:limit]

    assessments = []
    present_map: dict[str, set[int]] = {}
    for qid in ids:
        cords = load_l1_cords(conn, qid)
        meta = inventory.get(qid, {})
        a = assess_hybrid(
            qid,
            cords,
            meta.get("alias"),
            meta.get("museum"),
            official,
            relations,
        )
        assessments.append(a)
        present_map[qid] = present_values(cords)

    assessments.sort(key=lambda a: (-a["adjusted"], -a["block_share"], a["quipu_id"]))

    # Señuelos
    rng = np.random.default_rng(seed + 77)
    decoys = [decoy_blocks(official, rels_by_block, rng) for _ in range(n_decoys)]

    def specificity_p(qid: str) -> dict[str, Any]:
        true_share = block_share(official, present_map[qid])
        decoy_shares = np.array([block_share(d, present_map[qid]) for d in decoys])
        p = float((1 + (decoy_shares >= true_share - 1e-12).sum()) / (len(decoys) + 1))
        return {
            "true_share": round(true_share, 4),
            "decoy_mean_share": round(float(decoy_shares.mean()), 4),
            "specificity_p": round(p, 4),
            "significant_0_05": p < 0.05,
            "null_scores": [round(float(x), 4) for x in decoy_shares.tolist()],
        }

    # Max-statistic (corrección por selección del mejor)
    official_max = max((block_share(official, present_map[q]) for q in present_map), default=0.0)
    decoy_max = np.array(
        [max((block_share(d, present_map[q]) for q in present_map), default=0.0) for d in decoys]
    )
    max_p = float((1 + (decoy_max >= official_max - 1e-12).sum()) / (len(decoys) + 1))

    k_min = 3
    true_hits = sum(
        1
        for q in present_map
        if any(sum(v in present_map[q] for v in b) >= k_min for b in official)
    )
    decoy_hits = np.array(
        [
            sum(
                1
                for q in present_map
                if any(sum(v in present_map[q] for v in b) >= k_min for b in d)
            )
            for d in decoys
        ]
    )
    hits_p = float((1 + (decoy_hits >= true_hits).sum()) / (len(decoys) + 1))

    top = assessments[:top_k]
    ranking_out = []
    perm_summaries = []
    specificity_rows = []

    for a in top:
        qid = a["quipu_id"]
        spec = specificity_p(qid)
        specificity_rows.append({"quipu_id": qid, **{k: v for k, v in spec.items() if k != "null_scores"}})
        print(f"Permutation {qid}…")
        perm = permutation_test(qid, n_perm=n_perm, seed=seed)
        (RESULTS_DIR / f"perm_{qid}.json").write_text(
            json.dumps(perm, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        # also save decoy hist for this candidate
        (RESULTS_DIR / f"decoy_{qid}.json").write_text(
            json.dumps(
                {
                    "quipu_id": qid,
                    "n_decoys": n_decoys,
                    "observed_share": spec["true_share"],
                    "null_scores": spec["null_scores"],
                    "specificity_p": spec["specificity_p"],
                    "significant_0_05": spec["significant_0_05"],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        perm_summaries.append({k: v for k, v in perm.items() if k != "null_scores"})
        row = {
            **{k: v for k, v in a.items() if k != "genre"},
            "features": a["genre"]["features"],
            "notes": a["genre"].get("notes", []),
            "specificity_p": spec["specificity_p"],
            "specificity_significant": spec["significant_0_05"],
            "decoy_mean_share": spec["decoy_mean_share"],
            "order_perm_p": perm["p_value"],
            "order_perm_significant": perm["significant_0_05"],
            "total_score": a["adjusted"],  # compat UI
        }
        ranking_out.append(row)

    conclusion = (
        f"Modelo Huánuco v{model.get('version', '?')} (bloques oficiales). "
        f"{len(assessments)} registros evaluados. "
        f"{true_hits} tienen ≥{k_min} valores de un bloque "
        f"(media señuelos {float(decoy_hits.mean()):.1f}, p={hits_p:.3f}). "
        f"Mejor block_share del corpus frente al mejor señuelo: p_max={max_p:.3f}. "
        "Coincidir con el modelo no identifica ni descifra un quipu."
    )

    # Honest reading of top
    if ranking_out:
        best = ranking_out[0]
        if max_p >= 0.05 and best["specificity_p"] >= 0.05:
            reading = (
                "Ningún candidato muestra coincidencia específica del modelo Huánuco "
                "frente a estructuras señuelo. El top 5 refleja compatibilidad relativa "
                "(género + presencia parcial), no un respaldo etnohistórico fuerte."
            )
        elif best["specificity_p"] < 0.05:
            reading = (
                f"{best['quipu_id']} supera señuelos en presencia de valores de bloque "
                f"(p={best['specificity_p']}), pero el estadístico máximo del corpus "
                f"tiene p={max_p:.3f}. Interpretar con cautela."
            )
        else:
            reading = (
                "Compatibilidad relativa detectada; la especificidad frente a señuelos "
                "no respalda un candidato único."
            )
    else:
        reading = "Sin candidatos."

    payload = {
        "model": {
            **load_huanuco_model(),
            "reference": {
                "id": model["id"],
                "version": model["version"],
                "status": model["status"],
                "blocks": model["structure"]["blocks"],
                "symmetry": model["structure"]["symmetry"],
                "administrative_reference": model["structure"]["administrative_reference"],
                "official_values": official,
            },
            "disclaimer": model.get("summary"),
        },
        "method": {
            "question": 2,
            "secondary": [1, 3],
            "hybrid": True,
            "sources": ["Firma Huánuco (género estructural)", "Kryvanta E07 (bloques + señuelos)"],
            "weights": {
                "block_values": 0.50,
                "block_relations": 0.30,
                "genre_signature": 0.20,
            },
            "n_decoys": n_decoys,
            "n_perm": n_perm,
            "seed": seed,
            "null_policy": "NULL / no available → excluded from sums (not zero)",
            "corpus": "Open Quipu Medium",
        },
        "ranking": ranking_out,
        "full_ranking_size": len(assessments),
        "all_scores": [
            {
                "quipu_id": a["quipu_id"],
                "score": a["adjusted"],
                "block_share": a["block_share"],
                "n_l1": a["n_l1"],
            }
            for a in assessments
        ],
        "corpus_controls": {
            "max_statistic_p": round(max_p, 4),
            "records_with_ge3_block_values": true_hits,
            "decoy_ge3_mean": round(float(decoy_hits.mean()), 4),
            "decoy_ge3_p": round(hits_p, 4),
            "n_decoys": n_decoys,
        },
        "specificity": specificity_rows,
        "conclusion": conclusion,
        "reading": reading,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "ranking.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (RESULTS_DIR / "permutations.json").write_text(
        json.dumps(perm_summaries, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (RESULTS_DIR / "model.json").write_text(
        json.dumps(payload["model"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (RESULTS_DIR / "specificity.json").write_text(
        json.dumps(
            {
                "rows": specificity_rows,
                "corpus_controls": payload["corpus_controls"],
                "conclusion": conclusion,
                "reading": reading,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # candidates detail for UI
    detail = {}
    for item in ranking_out:
        qid = item["quipu_id"]
        rows = conn.execute(
            """
            SELECT cord_id, recorded_order, total_value, color_pattern, value_status, color_status,
                   okr_level, parent_cord_id, okr_group_id, group_spacing_cm
            FROM cord WHERE quipu_id=? ORDER BY okr_level, recorded_order, cord_id
            """,
            (qid,),
        ).fetchall()
        meta = conn.execute(
            "SELECT quipu_id, alias, museum, provenance, okr_ids, image_url FROM quipu WHERE quipu_id=?",
            (qid,),
        ).fetchone()
        detail[qid] = {
            "meta": dict(meta) if meta else {},
            "cords": [dict(r) for r in rows],
            "assessment": item,
        }
    (RESULTS_DIR / "candidates.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return payload


def sync_frontend() -> None:
    import shutil

    pub = ROOT / "frontend" / "public" / "data"
    pub.mkdir(parents=True, exist_ok=True)
    for f in RESULTS_DIR.glob("*.json"):
        shutil.copy(f, pub / f.name)
    print(f"Synced → {pub}")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--top", type=int, default=5)
    p.add_argument("--n-decoys", type=int, default=N_DECOYS)
    p.add_argument("--n-perm", type=int, default=N_PERM)
    p.add_argument("--limit", type=int, default=None)
    args = p.parse_args()

    print("Hybrid scan (Firma × Kryvanta)…")
    payload = run_hybrid(
        top_k=args.top, n_decoys=args.n_decoys, n_perm=args.n_perm, limit=args.limit
    )
    sync_frontend()
    print("\nTOP", args.top)
    for i, a in enumerate(payload["ranking"], 1):
        print(
            f"{i}. {a['quipu_id']} adj={a['adjusted']:.3f} "
            f"block={a['block_share']:.2f} rel={a['relation_score']:.2f} "
            f"genre={a['genre_score']:.2f} spec_p={a['specificity_p']} "
            f"perm_p={a['order_perm_p']}"
        )
    print("\n", payload["reading"])
    print(payload["conclusion"])
