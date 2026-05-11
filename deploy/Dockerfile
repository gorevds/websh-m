FROM python:3.12-slim

LABEL org.opencontainers.image.title="websh-m"
LABEL org.opencontainers.image.description="Mobile-first PWA fork of websh with push notifications for AI agents"
LABEL org.opencontainers.image.source="https://github.com/gorevds/websh-m"
LABEL org.opencontainers.image.licenses="MIT"

RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-client \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -r -m -d /home/websh -s /bin/false websh

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py index.html websh.js ./
COPY assets/ ./assets/
COPY server_modules/ ./server_modules/

USER websh

ENV PORT=8765 HOST=0.0.0.0 \
    SESSION_TIMEOUT=300 MAX_SESSIONS=10 \
    WEBSH_M_STATE=/home/websh/.websh-m/state.json

EXPOSE 8765

CMD ["python3", "server.py"]
