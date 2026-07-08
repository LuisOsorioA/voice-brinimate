FROM python:3.12-slim

# Run as non-root
RUN useradd --create-home --shell /usr/sbin/nologin brinivoice
WORKDIR /srv/brinimatevoice

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

USER brinivoice
EXPOSE 5510

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:5510/health',timeout=4).status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5510"]
