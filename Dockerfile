FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    GASTOS_DB_PATH=/data/gastos.db

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# Usuário sem root; /data deve ser um volume persistente.
RUN useradd --uid 1000 --no-create-home app && mkdir /data && chown app:app /data
USER app

CMD ["python", "-m", "app"]
