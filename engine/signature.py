"""
Firma Huánuco — motor de género etnohistórico (modelo Alejo Rojas / visita 1549).

Formaliza el Quipu de Huánuco (QU1001) como una firma medible y la aplica al
corpus Open Quipu Medium. NULL / value_status != available NUNCA se trata como 0.
"""

from __future__ import annotations

import json
import math
import random
import sqlite3
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Optional

# --- Modelo de referencia QU1001 -------------------------------------------------

# Bloques del protocolo (subsidiarias fuera de suma; 22-24 fuera de suma)
HUANUCO_STATE_ORDERS = [1, 2, 3, 4, 5, 6, 25]  # 800 + 700 + 500 = 2000
HUANUCO_LOCAL_ORDERS = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 26]
HUANUCO_EXCLUDED_ORDERS = [22, 23, 24]
HUANUCO_STATE_TARGET = 2000
HUANUCO_LOCAL_TARGET = 1880  # asimétrico a propósito (580 ≠ 700)

# Subgrupos del modelo (orden L1)
HUANUCO_GROUPS = [
    {"id": 1, "name": "estatal_pareja_400", "orders": [1, 2], "sum": 800, "block": "estatal"},
    {"id": 2, "name": "estatal_yanaconas_mitmas", "orders": [3, 4, 5, 6], "sum": 700, "block": "estatal"},
    {"id": 3, "name": "local_extractores_tejedores", "orders": [7, 8, 9, 10, 11, 12], "sum": 800, "block": "local"},
    {"id": 4, "name": "local_pastores_productores", "orders": [13, 14, 15, 16, 17, 18, 19, 20, 21], "sum": 580, "block": "local"},
    {"id": 5, "name": "fuera_de_suma", "orders": [22, 23, 24], "sum": 148, "block": "excluido"},
    {"id": 6, "name": "estatal_terminal_500", "orders": [25], "sum": 500, "block": "estatal"},
    {"id": 7, "name": "local_terminal_500", "orders": [26], "sum": 500, "block": "local"},
]

ROOT = Path(__file__).resolve().parents[1]
CORPUS_DB = ROOT.parent / "quipus" / "medium" / "quipus.sqlite"
HUANUCO_DB = ROOT.parent / "huanuco.sqlite"
RESULTS_DIR = ROOT / "results"


@dataclass
class Cord:
    cord_id: str
    recorded_order: Optional[int]
    total_value: Optional[int]
    color_pattern: Optional[str]
    value_status: str
    color_status: str
    okr_level: int
    parent_cord_id: Optional[str]
    okr_group_id: Optional[int]
    group_spacing_cm: Optional[float]

    @property
    def usable_value(self) -> Optional[int]:
        if self.value_status != "available" or self.total_value is None:
            return None
        return int(self.total_value)


@dataclass
class FeatureScore:
    name: str
    score: float  # 0..1
    weight: float
    evidence: dict[str, Any] = field(default_factory=dict)

    @property
    def weighted(self) -> float:
        return self.score * self.weight


@dataclass
class QuipuAssessment:
    quipu_id: str
    alias: Optional[str]
    museum: Optional[str]
    n_l1: int
    n_usable: int
    completeness: float
    total_score: float
    features: list[FeatureScore]
    top_partition: Optional[dict[str, Any]] = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def connect(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    return conn


def load_huanuco_model() -> dict[str, Any]:
    conn = connect(HUANUCO_DB)
    cords = [
        Cord(**{k: r[k] for k in Cord.__dataclass_fields__})
        for r in conn.execute(
            """
            SELECT cord_id, recorded_order, total_value, color_pattern, value_status,
                   color_status, okr_level, parent_cord_id, okr_group_id, group_spacing_cm
            FROM cord WHERE quipu_id='QU1001' ORDER BY okr_level, recorded_order, cord_id
            """
        )
    ]
    l1 = [c for c in cords if c.okr_level == 1]
    state_sum = sum(c.usable_value or 0 for c in l1 if c.recorded_order in HUANUCO_STATE_ORDERS)
    local_sum = sum(c.usable_value or 0 for c in l1 if c.recorded_order in HUANUCO_LOCAL_ORDERS)
    return {
        "quipu_id": "QU1001",
        "alias": "Huánuco (modern reconstruction)",
        "state_target": HUANUCO_STATE_TARGET,
        "local_target": HUANUCO_LOCAL_TARGET,
        "state_sum": state_sum,
        "local_sum": local_sum,
        "asymmetry_note": "Local suma 1880 (subgrupo 580), no 2000. No forzar simetría.",
        "groups": HUANUCO_GROUPS,
        "cords": [asdict(c) for c in cords],
        "source": "Visita 1549 chupaychos / modelo Alejo Rojas",
        "ethno_notes": [
            "El contraste estatal/local está en la pregunta colonial: servicios al Inca en el Cuzco e fuera de él.",
            "4000 = 4 waranqas de referencia administrativa, no un censo literal de tributarios.",
            "400 se lee como unidades domésticas/parejas, no como 200 varones.",
            "Entre el tramo estatal (hasta #6) y el local (#7…) se espera un corte espacial / salto de espaciado.",
            "Los colores del modelo QU1001 son asignación analítica del especialista; la visita no registra colores.",
            "Cuerdas añadidas en otro evento histórico (p.ej. post-1523) no definen el sistema madre ~1490.",
        ],
        "local_categories": [
            "Extractores",
            "Tejedores",
            "Pastores",
            "Productores",
            "Cazadores",
            "Artesanos",
        ],
        "color_policy": {
            "status": "interpretation",
            "note": "Color en QU1001 ≠ dato colonial. En el corpus arqueológico el color sí viene de OKR; el contraste cromático del modelo es hipótesis operativa.",
        },
    }


def load_quipu_inventory(conn: sqlite3.Connection) -> list[dict]:
    return [
        dict(r)
        for r in conn.execute("SELECT quipu_id, alias, museum, provenance, okr_ids, image_url FROM quipu")
    ]


def load_l1_cords(conn: sqlite3.Connection, quipu_id: str) -> list[Cord]:
    rows = conn.execute(
        """
        SELECT cord_id, recorded_order, total_value, color_pattern, value_status,
               color_status, okr_level, parent_cord_id, okr_group_id, group_spacing_cm
        FROM cord
        WHERE quipu_id=? AND okr_level=1 AND recorded_order IS NOT NULL
        ORDER BY recorded_order, cord_id
        """,
        (quipu_id,),
    )
    return [Cord(**{k: r[k] for k in Cord.__dataclass_fields__}) for r in rows]


def _safe_ratio(a: float, b: float) -> float:
    if a <= 0 or b <= 0:
        return 0.0
    return min(a, b) / max(a, b)


def _near_target(value: float, target: float, tol: float = 0.25) -> float:
    """1.0 si value ≈ target; 0 si se aleja más de tol relativo."""
    if target <= 0 or value <= 0:
        return 0.0
    rel = abs(value - target) / target
    if rel >= tol:
        return 0.0
    return 1.0 - rel / tol


# --- Features -------------------------------------------------------------------

def feature_dual_block(cords: list[Cord]) -> FeatureScore:
    """
    Busca una partición contigua L1 en dos bloques (A|B) cuyas sumas se aproximan
    a la proporción Huánuco (~2000:1880 ≈ 1.064) o a mitades cercanas.
    No usa valores no disponibles.
    """
    usable = [(i, c) for i, c in enumerate(cords) if c.usable_value is not None]
    evidence: dict[str, Any] = {"evaluated": False}
    if len(usable) < 8:
        return FeatureScore("dual_block", 0.0, 0.30, {"reason": "pocas_cuerdas_usables", **evidence})

    values = [c.usable_value for c in cords]  # None where missing
    n = len(cords)
    prefix = [0]
    usable_count = [0]
    for v in values:
        prefix.append(prefix[-1] + (v or 0))
        usable_count.append(usable_count[-1] + (1 if v is not None else 0))

    total = prefix[-1]
    if total <= 0:
        return FeatureScore("dual_block", 0.0, 0.30, {"reason": "suma_cero", **evidence})

    best = None
    # Corte entre i e i+1: bloque A = [0..i], B = [i+1..n-1]
    for cut in range(3, n - 3):
        a_sum = prefix[cut + 1]
        b_sum = total - a_sum
        a_n = usable_count[cut + 1]
        b_n = usable_count[-1] - a_n
        if a_n < 3 or b_n < 3 or a_sum <= 0 or b_sum <= 0:
            continue
        # Proporción objetivo estatal/local
        ratio_score = _safe_ratio(a_sum / b_sum, HUANUCO_STATE_TARGET / HUANUCO_LOCAL_TARGET)
        # También recompensar mitades cercanas (género dual)
        balance = _safe_ratio(a_sum, b_sum)
        # Escala: preferir bloques en el orden de cientos/miles (género administrativo)
        # Rechazar cuasi-ceros (p.ej. 8+8) aunque estén balanceados.
        maj = max(a_sum, b_sum)
        if maj < 50:
            scale = 0.0
        elif maj < 200:
            scale = 0.25 * _near_target(maj, HUANUCO_STATE_TARGET, tol=0.95)
        else:
            scale = _near_target(maj, HUANUCO_STATE_TARGET, tol=0.90)
        # Preferir que ambos bloques existan con peso
        score = 0.40 * ratio_score + 0.30 * balance + 0.30 * scale
        cand = {
            "cut_after_order": cords[cut].recorded_order,
            "cut_index": cut,
            "a_sum": a_sum,
            "b_sum": b_sum,
            "a_n": a_n,
            "b_n": b_n,
            "ratio": round(a_sum / b_sum, 4),
            "score": score,
        }
        if best is None or score > best["score"]:
            best = cand

    if best is None:
        return FeatureScore("dual_block", 0.0, 0.30, {"reason": "sin_particion", **evidence})

    evidence = {"evaluated": True, "best_partition": best, "total_sum": total}
    return FeatureScore("dual_block", float(best["score"]), 0.30, evidence)


def feature_paired_equals(cords: list[Cord]) -> FeatureScore:
    """Pares de valores iguales contiguos o con 1 de separación (como 400/400, 150/150)."""
    vals = [c.usable_value for c in cords]
    pairs = []
    for i in range(len(vals) - 1):
        if vals[i] is None:
            continue
        if vals[i + 1] == vals[i] and vals[i] > 0:
            pairs.append({"orders": [cords[i].recorded_order, cords[i + 1].recorded_order], "value": vals[i]})
        elif i + 2 < len(vals) and vals[i + 2] == vals[i] and vals[i] > 0 and vals[i + 1] != vals[i]:
            pairs.append(
                {
                    "orders": [cords[i].recorded_order, cords[i + 2].recorded_order],
                    "value": vals[i],
                    "gap": True,
                }
            )
    # Huánuco tiene varios pares; normalizar por densidad
    density = len(pairs) / max(1, len([v for v in vals if v is not None]) / 2)
    score = min(1.0, density / 0.35)  # ~3-4 pares en ~26 cuerdas ≈ bueno
    return FeatureScore(
        "paired_equals",
        score,
        0.15,
        {"pair_count": len(pairs), "pairs": pairs[:12], "density": round(density, 3)},
    )


def feature_terminal_summaries(cords: list[Cord], partition: Optional[dict] = None) -> FeatureScore:
    """
    Cuerdas terminales de alto valor al final de bloques (Huánuco: dos 500).
    Si hay partición, mira el final de A y el final de B.
    """
    vals = [(c.recorded_order, c.usable_value) for c in cords if c.usable_value is not None]
    if len(vals) < 6:
        return FeatureScore("terminal_summaries", 0.0, 0.15, {"reason": "pocos_valores"})

    usable_vals = [v for _, v in vals]
    median = sorted(usable_vals)[len(usable_vals) // 2]
    high = [v for v in usable_vals if v >= max(median * 2, 1)]

    terminals = []
    # Últimas 2 del total
    for order, v in vals[-2:]:
        if v is not None and median > 0 and v >= median * 1.5:
            terminals.append({"order": order, "value": v, "role": "tail"})

    if partition:
        cut = partition.get("cut_index")
        if cut is not None and 0 <= cut < len(cords):
            left = cords[: cut + 1]
            for c in reversed(left):
                if c.usable_value is not None:
                    if median > 0 and c.usable_value >= median * 1.5:
                        terminals.append(
                            {"order": c.recorded_order, "value": c.usable_value, "role": "end_of_A"}
                        )
                    break

    # Buscar valor ~500 relativo a escala (si total ~4000, 500 es 1/8)
    total = sum(usable_vals)
    target_term = total / 8 if total else 500
    near500 = sum(1 for _, v in vals if _near_target(v, target_term, tol=0.4) > 0.5)

    score = min(1.0, 0.4 * min(len(terminals), 2) / 2 + 0.4 * min(near500, 2) / 2 + 0.2 * (1 if high else 0))
    return FeatureScore(
        "terminal_summaries",
        score,
        0.15,
        {"terminals": terminals[:6], "near_scale_terminals": near500, "median": median},
    )


def feature_color_block_contrast(cords: list[Cord], partition: Optional[dict] = None) -> FeatureScore:
    """
    Contraste cromático entre bloques A/B + series de 3.

    Peso reducido: en el modelo Huánuco los colores son asignación analítica
    del especialista (la visita 1549 no registra colores).
    """
    colors = [c.color_pattern for c in cords if c.color_status == "complete" and c.color_pattern]

    def series_of_three(seq: list[str]) -> int:
        count = 0
        i = 0
        while i < len(seq):
            j = i
            while j < len(seq) and seq[j] == seq[i]:
                j += 1
            if j - i >= 3:
                count += 1
            i = j
        return count

    series = series_of_three(colors)
    contrast = 0.0
    detail: dict[str, Any] = {
        "series_of_three": series,
        "verification": "interpretation",
        "note": "Colores del modelo QU1001 son asignación analítica; la fuente colonial no los registra.",
    }

    if partition and partition.get("cut_index") is not None:
        cut = partition["cut_index"]
        a_cols = [c.color_pattern for c in cords[: cut + 1] if c.color_pattern]
        b_cols = [c.color_pattern for c in cords[cut + 1 :] if c.color_pattern]
        if a_cols and b_cols:
            a_set, b_set = set(a_cols), set(b_cols)
            jaccard = len(a_set & b_set) / len(a_set | b_set)
            contrast = 1.0 - jaccard  # más distinto = mejor
            detail["a_colors"] = sorted(a_set)[:8]
            detail["b_colors"] = sorted(b_set)[:8]
            detail["jaccard"] = round(jaccard, 3)

    score = min(1.0, 0.55 * contrast + 0.45 * min(series / 2, 1.0))
    return FeatureScore("color_contrast_series", score, 0.10, detail)


def feature_spacing_break(cords: list[Cord], partition: Optional[dict] = None) -> FeatureScore:
    """
    Salto de espaciado entre grupos (aporte del modelo: corte macro estatal→local
    entre cuerdas 6 y 7). Usa group_spacing_cm una vez por grupo; 0 registrado ≠ NULL.
    """
    spacings: list[dict[str, Any]] = []
    seen: set[Any] = set()
    for c in cords:
        if c.okr_level != 1 or c.group_spacing_cm is None:
            continue
        key = c.okr_group_id if c.okr_group_id is not None else ("ord", c.recorded_order)
        if key in seen:
            continue
        seen.add(key)
        spacings.append(
            {
                "order": c.recorded_order,
                "spacing_cm": float(c.group_spacing_cm),
                "group_id": c.okr_group_id,
            }
        )

    if len(spacings) < 2:
        return FeatureScore(
            "spacing_break",
            0.0,
            0.08,
            {"reason": "pocos_espaciados", "n": len(spacings)},
        )

    vals = [s["spacing_cm"] for s in spacings]
    positive = [v for v in vals if v > 0]
    detail: dict[str, Any] = {
        "n_groups_with_spacing": len(spacings),
        "spacings": spacings[:12],
        "source": "bases2026 / exposición modelo Huánuco (corte espacial entre bloques)",
        "verification": "interpretation",
    }
    if not positive:
        detail["note"] = "espaciados registrados en 0; sin salto positivo"
        return FeatureScore("spacing_break", 0.15, 0.08, detail)

    med = sorted(positive)[len(positive) // 2]
    max_sp = max(positive)
    ratio = max_sp / med if med > 0 else (2.0 if max_sp > 0 else 0.0)
    # ratio 1→0, ratio 4→1
    score = min(1.0, max(0.0, (ratio - 1.0) / 3.0))

    near_cut = False
    if partition and partition.get("cut_after_order") is not None:
        cut = partition["cut_after_order"]
        for s in spacings:
            if s["order"] == cut and s["spacing_cm"] >= med * 1.5 and s["spacing_cm"] > 0:
                near_cut = True
                score = min(1.0, score + 0.25)
                break

    detail.update(
        {
            "median_positive_cm": med,
            "max_spacing_cm": max_sp,
            "max_over_median": round(ratio, 3),
            "near_partition_cut": near_cut,
        }
    )
    return FeatureScore("spacing_break", score, 0.08, detail)


def feature_hierarchical_subtotals(cords: list[Cord], partition: Optional[dict] = None) -> FeatureScore:
    """
    Dentro de cada bloque, busca subgrupos contiguos cuyas sumas se acercan a
    proporciones tipo 800/700/500 (normalizadas a la escala del bloque).
    """
    if not partition or partition.get("cut_index") is None:
        return FeatureScore("hierarchical_subtotals", 0.0, 0.15, {"reason": "sin_particion"})

    cut = partition["cut_index"]
    blocks = [cords[: cut + 1], cords[cut + 1 :]]
    hits = []

    def best_subgroup_match(block: list[Cord], targets_frac: list[float]) -> list[dict]:
        vals = [c.usable_value for c in block]
        total = sum(v for v in vals if v is not None)
        if total <= 0 or len(block) < 4:
            return []
        found = []
        # ventanas contiguas
        for i in range(len(block)):
            s = 0
            n_u = 0
            for j in range(i, len(block)):
                if vals[j] is None:
                    continue
                s += vals[j]
                n_u += 1
                if n_u < 1:
                    continue
                for frac in targets_frac:
                    target = total * frac
                    prox = _near_target(s, target, tol=0.3)
                    if prox >= 0.55:
                        found.append(
                            {
                                "orders": [block[i].recorded_order, block[j].recorded_order],
                                "sum": s,
                                "target": round(target, 1),
                                "frac": frac,
                                "prox": round(prox, 3),
                            }
                        )
        # quedarse con mejores no solapados greedy
        found.sort(key=lambda x: -x["prox"])
        chosen = []
        used = set()
        for f in found:
            span = range(f["orders"][0], f["orders"][1] + 1) if f["orders"][0] and f["orders"][1] else []
            # usar índices en vez de orders si orders no son densos
            key = (f["orders"][0], f["orders"][1], f["frac"])
            if key in used:
                continue
            chosen.append(f)
            used.add(key)
            if len(chosen) >= 3:
                break
        return chosen

    # Fracciones relativas al protocolo: 800/2000=0.4, 700/2000=0.35, 500/2000=0.25
    fracs = [0.40, 0.35, 0.25, 0.43, 0.31]  # incluye 800/1880 y 580/1880
    for bi, block in enumerate(blocks):
        hits.extend({**h, "block": "A" if bi == 0 else "B"} for h in best_subgroup_match(block, fracs))

    score = min(1.0, len(hits) / 4)
    return FeatureScore(
        "hierarchical_subtotals",
        score,
        0.15,
        {"matches": hits[:8], "match_count": len(hits)},
    )


def feature_completeness(cords: list[Cord]) -> FeatureScore:
    n = len(cords)
    usable = sum(1 for c in cords if c.usable_value is not None)
    color_ok = sum(1 for c in cords if c.color_status == "complete")
    if n == 0:
        return FeatureScore("completeness", 0.0, 0.08, {})
    score = 0.7 * (usable / n) + 0.3 * (color_ok / n)
    # Penalizar si hay muy pocas cuerdas para ser del género (~26)
    size = _near_target(n, 26, tol=0.7)  # 8..44 approx
    score = 0.75 * score + 0.25 * size
    return FeatureScore(
        "completeness",
        score,
        0.08,
        {"n_l1": n, "n_usable": usable, "n_color_complete": color_ok},
    )


def feature_admin_scale(cords: list[Cord]) -> FeatureScore:
    """
    Prior de escala administrativa (Huánuco ~3880 en servicios).
    Evita que micro-sumas perfectamente balanceadas (p.ej. 8+8) dominen el ranking.
    """
    total = sum(c.usable_value for c in cords if c.usable_value is not None)
    target = HUANUCO_STATE_TARGET + HUANUCO_LOCAL_TARGET  # 3880
    if total <= 0:
        return FeatureScore("admin_scale", 0.0, 0.12, {"total": total})
    # log-distance: score alto entre ~200 y ~20000
    log_t = math.log10(target)
    log_v = math.log10(max(total, 1))
    dist = abs(log_v - log_t)
    score = max(0.0, 1.0 - dist / 1.6)  # 1.6 décadas de tolerancia
    if total < 40:
        score *= 0.15
    elif total < 120:
        score *= 0.45
    return FeatureScore("admin_scale", score, 0.12, {"total": total, "target": target})


def assess_quipu(
    quipu_id: str,
    cords: list[Cord],
    alias: Optional[str] = None,
    museum: Optional[str] = None,
) -> QuipuAssessment:
    dual = feature_dual_block(cords)
    partition = dual.evidence.get("best_partition") if dual.evidence.get("evaluated") else None

    features = [
        dual,
        feature_paired_equals(cords),
        feature_terminal_summaries(cords, partition),
        feature_color_block_contrast(cords, partition),
        feature_hierarchical_subtotals(cords, partition),
        feature_spacing_break(cords, partition),
        feature_completeness(cords),
        feature_admin_scale(cords),
    ]
    total = sum(f.weighted for f in features)
    # Normalizar por suma de pesos (debería ser 1.0)
    weight_sum = sum(f.weight for f in features) or 1.0
    total_norm = total / weight_sum

    usable = sum(1 for c in cords if c.usable_value is not None)
    notes = []
    if usable < len(cords):
        notes.append(
            f"{len(cords) - usable} cuerdas L1 sin valor usable (NULL≠0); no entran en sumas."
        )
    if partition:
        notes.append(
            f"Mejor partición tras orden {partition['cut_after_order']}: "
            f"A={partition['a_sum']} / B={partition['b_sum']} (ratio {partition['ratio']})."
        )

    return QuipuAssessment(
        quipu_id=quipu_id,
        alias=alias,
        museum=museum,
        n_l1=len(cords),
        n_usable=usable,
        completeness=usable / len(cords) if cords else 0.0,
        total_score=round(total_norm, 4),
        features=features,
        top_partition=partition,
        notes=notes,
    )


def scan_corpus(
    min_l1: int = 10,
    max_l1: int = 80,
    limit: Optional[int] = None,
) -> list[QuipuAssessment]:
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
            HAVING n BETWEEN ? AND ?
            ORDER BY quipu_id
            """,
            (min_l1, max_l1),
        )
    ]
    if limit:
        ids = ids[:limit]

    results = []
    for qid in ids:
        cords = load_l1_cords(conn, qid)
        meta = inventory.get(qid, {})
        results.append(
            assess_quipu(qid, cords, alias=meta.get("alias"), museum=meta.get("museum"))
        )
    results.sort(key=lambda a: (-a.total_score, -a.completeness, a.quipu_id))
    return results


def permute_orders(cords: list[Cord], rng: random.Random) -> list[Cord]:
    """Mezcla el orden de las cuerdas manteniendo atributos de cada cuerda juntos."""
    shuffled = cords[:]
    rng.shuffle(shuffled)
    # reasignar recorded_order secuencial para la evaluación estructural
    out = []
    for i, c in enumerate(shuffled, start=1):
        out.append(
            Cord(
                cord_id=c.cord_id,
                recorded_order=i,
                total_value=c.total_value,
                color_pattern=c.color_pattern,
                value_status=c.value_status,
                color_status=c.color_status,
                okr_level=c.okr_level,
                parent_cord_id=c.parent_cord_id,
                okr_group_id=c.okr_group_id,
                group_spacing_cm=c.group_spacing_cm,
            )
        )
    return out


def permutation_test(
    quipu_id: str,
    n_perm: int = 200,
    seed: int = 1549,
) -> dict[str, Any]:
    """
    Nivel 3: si el score depende del orden, mezclar N veces y comparar.
    H0: el patrón es compatible con un orden aleatorio de las mismas cuerdas.
    """
    conn = connect(CORPUS_DB)
    cords = load_l1_cords(conn, quipu_id)
    observed = assess_quipu(quipu_id, cords)
    rng = random.Random(seed)
    null_scores = []
    for _ in range(n_perm):
        perm = permute_orders(cords, rng)
        null_scores.append(assess_quipu(quipu_id, perm).total_score)

    ge = sum(1 for s in null_scores if s >= observed.total_score)
    p = (ge + 1) / (n_perm + 1)
    return {
        "quipu_id": quipu_id,
        "n_perm": n_perm,
        "seed": seed,
        "observed_score": observed.total_score,
        "null_mean": round(sum(null_scores) / len(null_scores), 4),
        "null_max": max(null_scores),
        "null_min": min(null_scores),
        "p_value": round(p, 4),
        "significant_0_05": p < 0.05,
        "interpretation": (
            "El orden registrado obtiene un score raro bajo permutación (evidencia de regularidad)."
            if p < 0.05
            else "El score no supera claramente el azar de reordenar las mismas cuerdas."
        ),
        "null_scores": null_scores,
    }


def export_results(assessments: list[QuipuAssessment], top_k: int = 5) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    model = load_huanuco_model()
    top = assessments[:top_k]
    payload = {
        "model": {
            "quipu_id": model["quipu_id"],
            "alias": model["alias"],
            "state_sum": model["state_sum"],
            "local_sum": model["local_sum"],
            "asymmetry_note": model["asymmetry_note"],
            "groups": model["groups"],
            "cords": model["cords"],
        },
        "method": {
            "question": 2,
            "secondary": [1, 3],
            "weights": {
                "dual_block": 0.30,
                "paired_equals": 0.15,
                "terminal_summaries": 0.15,
                "color_contrast_series": 0.15,
                "hierarchical_subtotals": 0.15,
                "completeness": 0.08,
                "admin_scale": 0.12,
            },
            "null_policy": "value_status!=available or total_value IS NULL → excluded from sums (not zero)",
            "corpus": "Open Quipu Medium (600 quipus)",
        },
        "ranking": [a.to_dict() for a in top],
        "full_ranking_size": len(assessments),
        "all_scores": [{"quipu_id": a.quipu_id, "score": a.total_score, "n_l1": a.n_l1} for a in assessments],
    }
    out = RESULTS_DIR / "ranking.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Firma Huánuco scanner")
    p.add_argument("--scan", action="store_true")
    p.add_argument("--permute", type=str, help="QU id for permutation test")
    p.add_argument("--n-perm", type=int, default=200)
    p.add_argument("--top", type=int, default=5)
    p.add_argument("--limit", type=int, default=None)
    args = p.parse_args()

    if args.scan:
        print("Scanning corpus…")
        assessments = scan_corpus(limit=args.limit)
        path = export_results(assessments, top_k=args.top)
        print(f"Wrote {path}")
        print("\nTOP", args.top)
        for i, a in enumerate(assessments[: args.top], 1):
            print(f"{i}. {a.quipu_id}  score={a.total_score:.4f}  L1={a.n_l1} usable={a.n_usable}  {a.alias or ''}")
            if a.top_partition:
                part = a.top_partition
                print(f"   partition A={part['a_sum']} B={part['b_sum']} cut@{part['cut_after_order']}")

        # permutation on top candidates
        perm_results = []
        for a in assessments[: args.top]:
            print(f"\nPermutation test {a.quipu_id}…")
            pr = permutation_test(a.quipu_id, n_perm=args.n_perm)
            perm_results.append({k: v for k, v in pr.items() if k != "null_scores"})
            # keep scores separately for charts
            (RESULTS_DIR / f"perm_{a.quipu_id}.json").write_text(
                json.dumps(pr, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"  observed={pr['observed_score']} p={pr['p_value']} sig={pr['significant_0_05']}")

        (RESULTS_DIR / "permutations.json").write_text(
            json.dumps(perm_results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        # also dump model alone for frontend
        (RESULTS_DIR / "model.json").write_text(
            json.dumps(load_huanuco_model(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("\nDone.")

    if args.permute:
        pr = permutation_test(args.permute, n_perm=args.n_perm)
        print(json.dumps({k: v for k, v in pr.items() if k != "null_scores"}, indent=2))
