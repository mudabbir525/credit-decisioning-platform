FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn pydantic
COPY decisioning ./decisioning
COPY service ./service
ENV DECISIONS_DB=/data/decisions.db
VOLUME /data
EXPOSE 8080
CMD ["uvicorn", "service.main:app", "--host", "0.0.0.0", "--port", "8080"]
