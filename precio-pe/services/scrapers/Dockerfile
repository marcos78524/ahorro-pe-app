# Imagen para Cloud Run Jobs. Cada tarea (CLOUD_RUN_TASK_INDEX) procesa una tienda.
FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
COPY scrapers ./scrapers
COPY retailers.yaml .
RUN pip install --no-cache-dir .
CMD ["python", "-m", "scrapers.run_job"]
