FROM python:3.14-slim

ARG INSTALL_LAYA=false

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements/base.txt requirements/prod.txt requirements/laya.txt ./requirements/
RUN pip install --upgrade pip && \
    pip install -r requirements/prod.txt && \
    if [ "$INSTALL_LAYA" = "true" ]; then pip install -r requirements/laya.txt; fi

RUN useradd --create-home --uid 10001 appuser

COPY . .

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
