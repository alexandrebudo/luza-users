FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DB_PATH=/data/usuarios.db
WORKDIR /srv
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir . \
 && useradd -u 10001 -m app && mkdir -p /data && chown app /data
USER 10001
EXPOSE 8080
# uvicorn trata SIGTERM com encerramento gracioso (RES-06)
CMD ["uvicorn", "timesheet_usuarios.principal:app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--no-access-log", "--timeout-graceful-shutdown", "20"]
