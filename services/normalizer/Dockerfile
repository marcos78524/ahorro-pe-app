# Tarea por lotes: normaliza con IA los productos pendientes y termina.
FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
COPY normalizer ./normalizer
RUN pip install --no-cache-dir .
CMD ["python", "-m", "normalizer.batch"]
