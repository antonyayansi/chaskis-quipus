"""
Agente de evidencia Firma Huánuco.
- Tools: ranking, candidate, model, controls, run_sql (readonly)
- Respuesta estructurada con steps (chain-of-thought / Trace UI)
- Sin OPENAI_API_KEY: ejecuta tools localmente (offline agent)
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
load_dotenv(Path("/app/.env"))  # docker-compose env_file

RESULTS = ROOT / "results"
CORPUS_DB = Path(
    os.getenv("CORPUS_DB", str(ROOT.parent / "quipus" / "medium" / "quipus.sqlite"))
)
HUANUCO_DB = Path(os.getenv("HUANUCO_DB", str(ROOT.parent / "huanuco.sqlite")))
ANALYSIS_DB = Path(
    os.getenv(
        "ANALYSIS_DB",
        str(ROOT / "frontend" / "public" / "data" / "analysis.sqlite"),
    )
)

app = FastAPI(title="Firma Huánuco · Agent", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM = """Eres el agente de evidencia de Firma Huánuco (Hackatón Quipu 2026).
Reglas:
1) Usa tools para obtener datos. Nunca inventes scores, p-values ni quipu_ids.
2) Si un dato no está en el output de tools, dilo.
3) Compatibilidad de género ≠ desciframiento. No crownees un quipu.
4) Colores de QU1001 son asignación analítica.
5) SQL solo SELECT; análisis: ranking/block_hits/controls/cord_sample; corpus: cord/quipu; huanuco: QU1001.
6) Si el usuario pide SQL, consulta, tabla o SELECT: llama list_sql_sources y luego run_sql (source=analysis salvo que pida corpus/huanuco).
7) Responde en Markdown. Para diagramas usa ```mermaid. En flowchart, TODA etiqueta con espacios, =, (), #, comas o : debe ir entre comillas dobles. Ejemplo: C["Valor 4000 = 4 waranqas"]. Etiquetas cortas (<60 chars). Cierra siempre ] ) }. No inventes datos.
8) Español, claro. Cita números exactos de las tools.
"""

FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|attach|pragma|create|replace|vacuum|reindex)\b",
    re.I,
)


def _read(name: str) -> Any:
    path = RESULTS / name
    if not path.exists():
        raise FileNotFoundError(name)
    return json.loads(path.read_text(encoding="utf-8"))


def tool_get_ranking_summary() -> dict[str, Any]:
    data = _read("ranking.json")
    rows = []
    for i, a in enumerate(data.get("ranking") or [], 1):
        rows.append(
            {
                "rank": i,
                "quipu_id": a.get("quipu_id"),
                "alias": a.get("alias"),
                "adjusted": a.get("adjusted", a.get("total_score")),
                "block_share": a.get("block_share"),
                "relation_score": a.get("relation_score"),
                "genre_score": a.get("genre_score"),
                "specificity_p": a.get("specificity_p"),
                "order_perm_p": a.get("order_perm_p"),
            }
        )
    return {
        "question": data.get("method", {}).get("question"),
        "weights": data.get("method", {}).get("weights"),
        "full_ranking_size": data.get("full_ranking_size"),
        "reading": data.get("reading"),
        "conclusion": data.get("conclusion"),
        "corpus_controls": data.get("corpus_controls"),
        "top5": rows,
    }


def tool_get_candidate(quipu_id: str) -> dict[str, Any]:
    qid = quipu_id.strip().upper()
    cands = _read("candidates.json")
    if qid not in cands:
        return {"error": f"{qid} no está en el top exportado", "available": list(cands.keys())}
    item = cands[qid]
    a = item.get("assessment") or {}
    return {
        "quipu_id": qid,
        "meta": item.get("meta"),
        "adjusted": a.get("adjusted", a.get("total_score")),
        "block_share": a.get("block_share"),
        "relation_score": a.get("relation_score"),
        "genre_score": a.get("genre_score"),
        "block_detail": a.get("block_detail"),
        "relations": a.get("relations"),
        "specificity_p": a.get("specificity_p"),
        "decoy_mean_share": a.get("decoy_mean_share"),
        "order_perm_p": a.get("order_perm_p"),
        "top_partition": a.get("top_partition"),
        "features": [
            {"name": f.get("name"), "score": f.get("score"), "weight": f.get("weight")}
            for f in (a.get("features") or [])
        ],
        "n_cords": len(item.get("cords") or []),
    }


def tool_get_model_notes() -> dict[str, Any]:
    m = _read("model.json")
    return {
        "quipu_id": m.get("quipu_id"),
        "state_sum": m.get("state_sum"),
        "local_sum": m.get("local_sum"),
        "asymmetry_note": m.get("asymmetry_note"),
        "ethno_notes": m.get("ethno_notes"),
        "local_categories": m.get("local_categories"),
        "color_policy": m.get("color_policy"),
        "reference": m.get("reference"),
    }


def tool_get_controls(quipu_id: Optional[str] = None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if (RESULTS / "specificity.json").exists():
        out["specificity"] = _read("specificity.json")
    if quipu_id:
        qid = quipu_id.strip().upper()
        for kind in ("decoy", "perm"):
            path = RESULTS / f"{kind}_{qid}.json"
            if path.exists():
                d = _read(path.name)
                out[kind] = {k: v for k, v in d.items() if k != "null_scores"}
                out[kind]["n_null_scores"] = len(d.get("null_scores") or [])
    return out


def tool_list_sql_sources() -> dict[str, Any]:
    return {
        "sources": {
            "analysis": {
                "path": "analysis.sqlite",
                "tables": ["ranking", "block_hits", "controls", "cord_sample"],
                "note": "Derivado sellado del ranking (también en /data/analysis.sqlite para sql.js)",
            },
            "corpus": {
                "path": "quipus/medium/quipus.sqlite",
                "tables": ["quipu", "cord"],
                "note": "Open Quipu Medium readonly",
            },
            "huanuco": {
                "path": "huanuco.sqlite",
                "tables": ["quipu", "cord"],
                "note": "Ficha QU1001 readonly",
            },
        },
        "examples": [
            "SELECT * FROM ranking ORDER BY rank",
            "SELECT quipu_id, block, found, missing FROM block_hits",
            "SELECT key, value FROM controls",
            "SELECT recorded_order, total_value, color_pattern FROM cord_sample WHERE quipu_id='QU0386'",
        ],
    }


def tool_run_sql(source: str = "analysis", sql: str = "", limit: int = 50) -> dict[str, Any]:
    sql_clean = (sql or "").strip().rstrip(";")
    if not sql_clean:
        return {"error": "sql vacío"}
    if FORBIDDEN_SQL.search(sql_clean):
        return {"error": "Solo SELECT permitido"}
    if not re.match(r"(?is)^\s*select\b", sql_clean):
        return {"error": "La consulta debe empezar con SELECT"}
    lim = max(1, min(int(limit or 50), 200))

    sources = {
        "analysis": ANALYSIS_DB,
        "corpus": CORPUS_DB,
        "huanuco": HUANUCO_DB,
    }
    path = sources.get(source)
    if path is None:
        return {"error": f"source inválido: {source}", "allowed": list(sources)}
    if not path.exists():
        return {"error": f"DB no encontrada: {path}"}

    wrapped = f"SELECT * FROM ({sql_clean}) AS q LIMIT {lim}"
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cur = conn.execute(wrapped)
        cols = [d[0] for d in cur.description or []]
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return {
            "source": source,
            "sql": sql_clean,
            "columns": cols,
            "row_count": len(rows),
            "rows": rows,
            "perspective": True,
        }
    except Exception as e:
        return {"error": str(e), "sql": sql_clean, "source": source}


DISPATCH = {
    "get_ranking_summary": lambda **_: tool_get_ranking_summary(),
    "get_candidate": lambda **kw: tool_get_candidate(kw["quipu_id"]),
    "get_model_notes": lambda **_: tool_get_model_notes(),
    "get_controls": lambda **kw: tool_get_controls(kw.get("quipu_id")),
    "list_sql_sources": lambda **_: tool_list_sql_sources(),
    "run_sql": lambda **kw: tool_run_sql(
        source=kw.get("source") or "analysis",
        sql=kw.get("sql") or "",
        limit=kw.get("limit") or 50,
    ),
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_ranking_summary",
            "description": "Top 5, lectura, conclusion y controles de corpus.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_candidate",
            "description": "Detalle de un quipu del top exportado.",
            "parameters": {
                "type": "object",
                "properties": {"quipu_id": {"type": "string"}},
                "required": ["quipu_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_model_notes",
            "description": "Notas etnohistóricas QU1001 y política de color.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_controls",
            "description": "Señuelos / permutaciones. Opcional quipu_id.",
            "parameters": {
                "type": "object",
                "properties": {"quipu_id": {"type": "string"}},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_sql_sources",
            "description": "Lista fuentes SQL readonly y ejemplos.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_sql",
            "description": "Ejecuta SELECT readonly. source=analysis|corpus|huanuco.",
            "parameters": {
                "type": "object",
                "properties": {
                    "source": {"type": "string", "enum": ["analysis", "corpus", "huanuco"]},
                    "sql": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["sql"],
                "additionalProperties": False,
            },
        },
    },
]


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[dict[str, str]] = Field(default_factory=list)


class StepOut(BaseModel):
    toolCallId: str
    name: str
    state: str  # input-available | output-available | output-error
    input: dict[str, Any] = Field(default_factory=dict)
    output: Any = None
    errorText: Optional[str] = None
    title: str = ""


class ChatOut(BaseModel):
    reply: str
    mode: str
    tools_used: list[str] = Field(default_factory=list)
    steps: list[StepOut] = Field(default_factory=list)
    tables: list[dict[str, Any]] = Field(default_factory=list)


def _tables_from_steps(steps: list[StepOut]) -> list[dict[str, Any]]:
    tables = []
    for s in steps:
        if s.name == "run_sql" and isinstance(s.output, dict) and s.output.get("rows") is not None:
            tables.append(
                {
                    "id": s.toolCallId,
                    "title": f"SQL · {s.output.get('source')}",
                    "sql": s.output.get("sql"),
                    "columns": s.output.get("columns") or [],
                    "rows": s.output.get("rows") or [],
                }
            )
        if s.name == "get_ranking_summary" and isinstance(s.output, dict) and s.output.get("top5"):
            rows = s.output["top5"]
            cols = list(rows[0].keys()) if rows else []
            tables.append(
                {
                    "id": s.toolCallId + "-rank",
                    "title": "Top 5",
                    "columns": cols,
                    "rows": rows,
                }
            )
    return tables


def _run_tool(name: str, args: dict[str, Any], call_id: str) -> StepOut:
    title_map = {
        "get_ranking_summary": "Leer ranking sellado",
        "get_candidate": f"Inspeccionar {args.get('quipu_id', 'candidato')}",
        "get_model_notes": "Leer notas del modelo Huánuco",
        "get_controls": "Leer controles señuelos/barajas",
        "list_sql_sources": "Listar fuentes SQL",
        "run_sql": f"SQL [{args.get('source', 'analysis')}]",
    }
    fn = DISPATCH.get(name)
    if not fn:
        return StepOut(
            toolCallId=call_id,
            name=name,
            state="output-error",
            input=args,
            errorText=f"tool desconocida: {name}",
            title=f"Falló {name}",
        )
    try:
        out = fn(**args)
        err = isinstance(out, dict) and out.get("error")
        return StepOut(
            toolCallId=call_id,
            name=name,
            state="output-error" if err else "output-available",
            input=args,
            output=None if err else out,
            errorText=str(out.get("error")) if err else None,
            title=title_map.get(name, name),
        )
    except Exception as e:
        return StepOut(
            toolCallId=call_id,
            name=name,
            state="output-error",
            input=args,
            errorText=str(e),
            title=f"Falló {name}",
        )


def offline_agent(message: str) -> ChatOut:
    msg = message.lower()
    steps: list[StepOut] = []
    n = 0

    def add(name: str, **args: Any) -> StepOut:
        nonlocal n
        n += 1
        step = _run_tool(name, args, f"offline-{n}")
        steps.append(step)
        return step

    # Heurística de plan offline (agente sin LLM)
    if any(k in msg for k in ("sql", "select", "query", "consulta", "tabla")):
        add("list_sql_sources")
        m = re.search(r"(select\b.+)", message, flags=re.I | re.S)
        if m:
            sql = m.group(1).strip()
        elif "hybrid" in msg or "adjusted" in msg:
            sql = "SELECT quipu_id, adjusted, block_share, genre_score, rank FROM ranking ORDER BY rank LIMIT 10"
        else:
            sql = "SELECT * FROM ranking ORDER BY rank LIMIT 10"
        source = "corpus" if "cord" in sql.lower() and "sample" not in sql.lower() else "analysis"
        if "huanuco" in msg or "qu1001" in msg:
            source = "huanuco"
        add("run_sql", source=source, sql=sql, limit=50)

    if any(k in msg for k in ("ranking", "top", "cinco", "candidato", "adj")) or not steps:
        add("get_ranking_summary")

    m = re.search(r"QU\d{4}", message.upper())
    if m or "0386" in msg:
        add("get_candidate", quipu_id=m.group(0) if m else "QU0386")

    if any(k in msg for k in ("modelo", "etno", "huanuco", "huánuco", "color", "waranq")):
        add("get_model_notes")

    if any(k in msg for k in ("señuelo", "senuelo", "decoy", "baraja", "permut", "azar", "p_max", "control")):
        add("get_controls", quipu_id=(m.group(0) if m else "QU0386"))

    # Compose reply from steps
    parts: list[str] = []
    for s in steps:
        if s.state != "output-available" or not isinstance(s.output, dict):
            if s.errorText:
                parts.append(f"{s.title}: error · {s.errorText}")
            continue
        o = s.output
        if s.name == "get_ranking_summary":
            parts.append(o.get("reading") or "")
            for r in o.get("top5") or []:
                parts.append(
                    f"#{r['rank']} {r['quipu_id']} adj={r['adjusted']} "
                    f"block={r['block_share']} spec_p={r['specificity_p']}"
                )
            cc = o.get("corpus_controls") or {}
            parts.append(f"p_max={cc.get('max_statistic_p')}")
        elif s.name == "get_candidate":
            parts.append(
                f"{o.get('quipu_id')}: adj={o.get('adjusted')} block={o.get('block_share')} "
                f"spec_p={o.get('specificity_p')}"
            )
            for b in o.get("block_detail") or []:
                parts.append(f"  {b.get('block')}: {b.get('found')} / falta {b.get('missing')}")
        elif s.name == "get_model_notes":
            parts.append(o.get("asymmetry_note") or "")
            for line in (o.get("ethno_notes") or [])[:3]:
                parts.append(f"- {line}")
        elif s.name == "get_controls":
            sp = o.get("specificity") or {}
            parts.append(sp.get("reading") or sp.get("conclusion") or "")
        elif s.name == "run_sql":
            parts.append(f"SQL ok · {o.get('row_count')} filas · source={o.get('source')}")
        elif s.name == "list_sql_sources":
            parts.append("Fuentes SQL: analysis | corpus | huanuco (solo SELECT)")

    reply = "\n".join(p for p in parts if p) or "Sin datos."
    # Envolver en Markdown; flowchart si hay ranking
    if any(s.name == "get_ranking_summary" and s.state == "output-available" for s in steps):
        reply = (
            "## Lectura\n\n"
            + reply
            + "\n\n### Flujo de scoring\n\n"
            + "```mermaid\n"
            + "flowchart LR\n"
            + "  A[Bloques 0.5] --> D[adjusted]\n"
            + "  B[Relaciones 0.3] --> D\n"
            + "  C[Género 0.2] --> D\n"
            + "  D --> E[Ranking + señuelos]\n"
            + "```\n"
        )
    elif any(s.name == "get_controls" for s in steps):
        reply = (
            "## Controles\n\n"
            + reply
            + "\n\n```mermaid\n"
            + "flowchart TD\n"
            + "  O[Observado] --> T{vs null señuelos/permut}\n"
            + "  T -->|p bajo| S[Específico al modelo]\n"
            + "  T -->|p alto| N[Compatible con azar]\n"
            + "```\n"
        )
    else:
        reply = reply if reply.startswith("#") else f"{reply}"
    return ChatOut(
        reply=reply,
        mode="offline-agent",
        tools_used=[s.name for s in steps],
        steps=steps,
        tables=_tables_from_steps(steps),
    )


def openai_agent(message: str, history: list[dict[str, str]]) -> ChatOut:
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM}]
    for h in history[-8:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": message})

    steps: list[StepOut] = []
    used: list[str] = []

    for round_i in range(6):
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2,
        )
        msg = resp.choices[0].message
        if msg.tool_calls:
            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments or "{}",
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                used.append(tc.function.name)
                step = _run_tool(tc.function.name, args, tc.id)
                steps.append(step)
                payload = (
                    {"error": step.errorText}
                    if step.state == "output-error"
                    else step.output
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(payload, ensure_ascii=False, default=str),
                    }
                )
            continue

        return ChatOut(
            reply=(msg.content or "").strip(),
            mode="openai-agent",
            tools_used=used,
            steps=steps,
            tables=_tables_from_steps(steps),
        )

    return ChatOut(
        reply="El agente agotó el presupuesto de tools. Reformula la pregunta.",
        mode="openai-agent",
        tools_used=used,
        steps=steps,
        tables=_tables_from_steps(steps),
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "openai_configured": bool(os.getenv("OPENAI_API_KEY")),
        "analysis_db": ANALYSIS_DB.exists(),
        "corpus_db": CORPUS_DB.exists(),
        "has_ranking": (RESULTS / "ranking.json").exists(),
    }


@app.post("/api/chat", response_model=ChatOut)
def chat(body: ChatIn) -> ChatOut:
    # SQL explícito → preferir agente offline (tool calls deterministas + tablas Perspective)
    msg_l = body.message.lower()
    force_sql = any(k in msg_l for k in ("sql", "select ", "consulta sql", "run_sql"))
    if force_sql or not os.getenv("OPENAI_API_KEY"):
        out = offline_agent(body.message)
        if force_sql and os.getenv("OPENAI_API_KEY"):
            out.mode = "sql-agent"
        return out
    try:
        return openai_agent(body.message, body.history)
    except Exception as e:
        offline = offline_agent(body.message)
        offline.reply = f"(OpenAI falló: {e})\n\n" + offline.reply
        offline.mode = "offline-agent"
        return offline


@app.post("/api/sql")
def sql_endpoint(payload: dict[str, Any]) -> dict[str, Any]:
    """Endpoint directo para Perspective / sql.js bridge."""
    return tool_run_sql(
        source=payload.get("source") or "analysis",
        sql=payload.get("sql") or "",
        limit=payload.get("limit") or 100,
    )


if __name__ == "__main__":
    import uvicorn

    if not ANALYSIS_DB.exists():
        from build_analysis_db import main as build_db

        build_db()

    host = os.getenv("ASSISTANT_HOST", "127.0.0.1")
    port = int(os.getenv("ASSISTANT_PORT", "8008"))
    uvicorn.run("assistant_api:app", host=host, port=port, reload=False)
