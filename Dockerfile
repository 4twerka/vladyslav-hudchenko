FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
ENV FLASK_APP=src/app.py
# УВАГА (безпека): SECRET_KEY свідомо НЕ вшито в образ.
# Його передають під час запуску: docker run -e SECRET_KEY=... / docker compose --env-file .env
EXPOSE 5000
CMD ["sh", "-c", "python src/db.py && flask run --host=0.0.0.0 --port=5000"]
