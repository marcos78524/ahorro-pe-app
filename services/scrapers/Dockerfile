# Tarea de extracción: recorre todas las tiendas activas de retailers.yaml y termina.
FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
COPY scrapers ./scrapers
COPY retailers.yaml .
RUN pip install --no-cache-dir .
CMD ["python", "-m", "scrapers.run_job"]
