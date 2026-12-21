FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git curl \
    && rm -rf /var/lib/apt/lists/*
COPY gen_repo.py /tmp/gen_repo.py
RUN python /tmp/gen_repo.py /app/ledger && rm /tmp/gen_repo.py
WORKDIR /app/ledger
