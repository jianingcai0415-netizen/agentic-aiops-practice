FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY aiops_rca ./aiops_rca
COPY data ./data
COPY run_demo.py ./
RUN mkdir -p /app/reports && chown -R appuser:appgroup /app

EXPOSE 8000
USER appuser
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/ready', timeout=2)"
CMD ["python", "-m", "uvicorn", "aiops_rca.api:app", "--host", "0.0.0.0", "--port", "8000"]
