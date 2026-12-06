"""Evalúa el modelo configurado (LLM_PROVIDER / LLM_MODEL) contra títulos etiquetados a mano.

Uso:  python eval/evaluate.py eval/muestra.csv
Amplía muestra.csv a 300-500 títulos reales antes de decidir el modelo de producción.
Cada ejecución llama al modelo una vez por fila (tiene costo).
"""
import csv
import sys
import time

from normalizer.llm import MODEL, PROVIDER, NormalizationRefused, extract

FIELDS = ["brand", "name", "content", "unit", "pack"]


def _eq(field: str, expected: str, got) -> bool:
    if got is None:
        return expected == ""
    if field in ("content", "pack"):
        return expected != "" and abs(float(expected) - float(got)) < 1e-6
    return expected.strip().lower() == str(got).strip().lower()


def main(path: str) -> None:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    hits = {f: 0 for f in FIELDS}
    perfect = refused = 0
    t0 = time.time()
    for r in rows:
        try:
            a = extract(r["title"])
        except NormalizationRefused:
            refused += 1
            continue
        ok = {f: _eq(f, r[f], getattr(a, f)) for f in FIELDS}
        for f, v in ok.items():
            hits[f] += v
        perfect += all(ok.values())
        if not all(ok.values()):
            print(f"✗ {r['title']}\n    esperado={ {f: r[f] for f in FIELDS} }\n    obtenido={a.model_dump()}")
    n = len(rows)
    print(f"\nProveedor={PROVIDER} modelo={MODEL}  filas={n}  tiempo={time.time() - t0:.1f}s")
    for f in FIELDS:
        print(f"  {f:8s} {hits[f] / n:6.1%}")
    print(f"  fila perfecta {perfect / n:6.1%}   rechazados {refused}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "eval/muestra.csv")
