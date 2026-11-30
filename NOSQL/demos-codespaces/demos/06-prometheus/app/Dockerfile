FROM python:3.12-slim
RUN pip install --no-cache-dir prometheus_client==0.21.1
COPY app.py /app.py
EXPOSE 8000
CMD ["python", "-u", "/app.py"]
