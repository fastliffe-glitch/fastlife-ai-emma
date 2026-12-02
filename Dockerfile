FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY emma emma
RUN useradd -m app && mkdir /data && chown app /data
USER app
ENV EMMA_DB=/data/emma.db
CMD ["sh", "-c", "uvicorn --factory emma.api:create_app --host 0.0.0.0 --port ${PORT:-8000}"]
