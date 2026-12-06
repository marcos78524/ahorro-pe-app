FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
COPY normalizer ./normalizer
RUN pip install --no-cache-dir .
ENV PORT=8080
CMD exec uvicorn normalizer.main:app --host 0.0.0.0 --port ${PORT}
