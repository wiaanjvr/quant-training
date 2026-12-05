FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /opt/quantum

COPY requirements.txt /opt/quantum/requirements.txt
COPY runner.py /opt/quantum/runner.py
COPY qcheck.py /opt/quantum/qcheck.py

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 build-essential \
    && pip install --no-cache-dir -r /opt/quantum/requirements.txt \
    && apt-get purge -y build-essential \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
