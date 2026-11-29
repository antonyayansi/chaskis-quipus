# Firma Huánuco

Hackatón Global del Quipu 2026 · equipo remoto · **Nivel 2** (Top 5 + evidencia)

---

## Empieza aquí · qué tocar, ver y probar

> **Demo en vivo (sin instalar):** [https://quipu.raox.cc](https://quipu.raox.cc)

### Recorrido rápido (2 minutos)

| # | Haz clic aquí | Qué verás / con qué puedes jugar |
|---|---------------|----------------------------------|
| 1 | [**Abrir líder QU0386**](https://quipu.raox.cc/?id=QU0386&tab=evidencia) | Evidencia del #1: nudos, bloques estatal/local, score, señuelos |
| 2 | Pestaña **Top 5** | Ranking completo; clic en cualquier fila para cambiar de candidato |
| 3 | Pestaña **Modelo** | QU1001 Huánuco: bloques 2000 / 1880, oficios, diagrama |
| 4 | Botón **Agente** | Pregunta en español sobre ranking/modelo (solo lee resultados ya calculados) |

**Historia en una línea:** de 560 quipus a 5 candidatos compatibles con el género Huánuco; priorizamos con evidencia, **no** desciframos ni coronamos un único quipu.

---

## Pregunta

**Principal:** Nivel 2 — top 5 quipus del corpus que mejor representan el género del modelo etnohistórico de Huánuco (QU1001 / visita 1549).

**Secundarias:** Nivel 1 (compatibilidad) y Nivel 3 (controles: permutación de orden + señuelos).

## Enfoque híbrido (Firma × Kryvanta)

Unificamos el trabajo del equipo:

| Capa | Origen | Qué aporta |
|------|--------|------------|
| Valores de bloques oficiales | Kryvanta `huanuco.json` v0.2 | (800+700)+500=2000 y (800+580)+500=1880; sin forzar 4000 |
| Relaciones de suma localizadas | Kryvanta E07 | Ventana de 12 cuerdas |
| Firma de género estructural | Firma Huánuco | Partición dual, pares, color, escala |
| Señuelos (200) | Kryvanta E07 | ¿La coincidencia es específica del modelo? |
| Permutación de orden | Firma Huánuco | ¿El orden registrado importa? |

**Score adjusted** = `0.5·block_share + 0.3·relations + 0.2·genre`

Una coincidencia **no** es un desciframiento.

Notas del modelo (exposición especialista): contraste estatal/local en la pregunta colonial; corte espacial esperado entre bloques; **colores de QU1001 = asignación analítica** (no están en la visita). Feature adicional: `spacing_break`.

## Estado

| Bloque | Estado |
|--------|--------|
| Motor híbrido + señuelos | Hecho |
| Scan Medium + top 5 | Hecho |
| Demo Vue (oficios + histogramas) | Hecho |
| Deploy público | Hecho · https://quipu.raox.cc |

## Resultado preliminar (híbrido)

Tras integrar el nulo de señuelos, la lectura es **cauta** (alineada con la auditoría E07 del equipo):

- Hay candidatos con presencia parcial de valores de bloque.
- La especificidad a nivel de selección del corpus (`p_max` señuelos) **no** respalda un único quipu “ganador”.
- El top 5 se presenta como **compatibilidad relativa**, con evidencia desglosada.

Ver `results/ranking.json` → campos `reading`, `conclusion`, `corpus_controls`.

## Stack

- Motor: Python 3 + NumPy + SQLite (`engine/hybrid_scan.py`, `engine/signature.py`)
- Modelo ref: `models/huanuco.json` (Kryvanta v0.2)
- Demo: Vue 3 + Vite + shadcn-vue
- Datos: Open Quipu Medium + ficha Huánuco

## Reproducir

```bash
python3 engine/hybrid_scan.py --top 5 --n-decoys 200 --n-perm 200
cd frontend && bun install && bun run dev
```

### Asistente de evidencia (opcional)

Explica resultados **ya calculados** (tools sobre `results/*.json`). No recalcula ni inventa scores.

```bash
cp .env.example .env   # pon OPENAI_API_KEY si quieres modo OpenAI
python3 engine/assistant_api.py   # :8008
# en otra terminal: bun run dev → botón Asistente
```

Sin key funciona en **modo offline** (respuestas desde JSON).

## Docker (VPS · puerto 3002)

```bash
cp .env.example .env          # OPENAI_API_KEY opcional
docker compose up -d --build
# → http://TU_IP:3002
```

- `web` sirve la SPA y hace proxy de `/api` al agente.
- `api` usa `results/` + `analysis.sqlite` embebidos.

```bash
docker compose logs -f
docker compose down
```

## Uso de IA

Herramientas de asistencia de código usadas en la implementación. Reglas de scoring ancladas al modelo oficial y a la metodología del equipo. El equipo puede explicar y modificar módulos en vivo.

## Contacto checkpoint

Equipo remoto · feedback bienvenido sobre pesos, señuelos y lectura de evidencia.
