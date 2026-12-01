FROM python:3.12-slim

WORKDIR /app/backend
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend /app/backend
COPY frontend /app/frontend
ENV PYTHONPATH=/app/backend
EXPOSE 8000
COPY deployment/start.sh /app/start.sh
RUN chmod +x /app/start.sh
CMD ["/app/start.sh"]
