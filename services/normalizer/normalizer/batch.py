"""Normalización por lotes. La ejecuta deploy/pipeline.sh después de cada extracción.

Procesa los listings que aún no tienen normalized_at, del más reciente al más antiguo.
Uso:  python -m normalizer.batch --limit 500

--limit acota cuántos productos se mandan a la IA en cada ejecución (control de gasto).
Los títulos ya vistos se resuelven desde la caché (title_hash) sin llamar a la IA.
"""
import argparse
import logging

from normalizer.llm import NormalizationRefused
from normalizer.core import _conn, normalize

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("normalizer.batch")

PENDING = """
SELECT kid, title FROM listing
WHERE normalized_at IS NULL AND active
ORDER BY first_seen DESC
LIMIT %s
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=500)
    args = ap.parse_args()

    with _conn() as conn:
        pending = conn.execute(PENDING, (args.limit,)).fetchall()
    ok = refused = failed = 0
    for row in pending:
        try:
            normalize(row)
            ok += 1
        except NormalizationRefused:
            # Se marca como revisado sin producto: no se vuelve a pagar por él.
            # Revisión manual: WHERE normalized_at IS NOT NULL AND product_id IS NULL
            with _conn() as conn:
                conn.execute("UPDATE listing SET normalized_at = now() WHERE kid = %s",
                             (row["kid"],))
            refused += 1
        except Exception:
            log.exception("error normalizando %s", row["kid"])
            failed += 1
    log.info("pendientes=%d ok=%d rechazados=%d errores=%d",
             len(pending), ok, refused, failed)


if __name__ == "__main__":
    main()
