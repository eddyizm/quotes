FROM python:3.14.11-alpine3.25
WORKDIR /usr/src/app
COPY . .
RUN pip install --upgrade pip setuptools wheel && pip install --no-cache-dir -r requirements.txt
CMD ["granian", \
    "--interface", "asgi", \
    "src.main:app" , \
    "--host", "0.0.0.0", \
    "--port", "8000", \
    "--workers", "2", \
    "--log-level", "info", \
    "--backlog", "1024", \
    "--no-access-log", \
    "--http2-keep-alive-timeout", "30" ]
