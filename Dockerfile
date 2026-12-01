# Python and the standard library are the only runtime dependencies.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY --chown=10001:10001 final_trackC_student3.py ./
COPY --chown=10001:10001 backend/ ./backend/
COPY --chown=10001:10001 frontend/ ./frontend/

USER 10001:10001
EXPOSE 8090
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python3", "-c", "import json, urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8090/api/state', timeout=4); d=json.load(r); assert d['mode'] in ('demo', 'external')"]

ENTRYPOINT ["python3", "final_trackC_student3.py"]
CMD ["--host", "0.0.0.0", "--mode", "demo"]
