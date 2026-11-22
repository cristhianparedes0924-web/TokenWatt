FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TOKENWATT_DB=/app/tokenwatt.db \
    TOKENWATT_LLM_BASE_URL=http://host.docker.internal:8765/v1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data
COPY docs/eval/SUMMARY.md ./docs/eval/SUMMARY.md
RUN pip install --no-cache-dir '.[app]' && \
    tokenwatt sync --offline --db "${TOKENWATT_DB}" && \
    python -m streamlit --version
EXPOSE 8501
CMD ["streamlit", "run", "src/tokenwatt/app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
