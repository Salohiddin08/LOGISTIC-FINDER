FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 LF_DB=/data/subscriptions.sqlite3
WORKDIR /service
COPY server/requirements.txt /service/server/requirements.txt
RUN pip install --no-cache-dir -r /service/server/requirements.txt && useradd --uid 10001 --create-home lf && mkdir /data && chown lf:lf /data && chmod 700 /data
COPY server /service/server
USER lf
EXPOSE 8000
CMD ["uvicorn","server.api:app","--host","0.0.0.0","--port","8000","--workers","1","--no-access-log"]
