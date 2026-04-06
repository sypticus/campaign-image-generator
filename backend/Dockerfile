# Stage 1: Build the React frontend
FROM node:18-alpine AS frontend-builder
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ .
RUN npm run build

# Stage 2: Python backend + built frontend
FROM python:3.11-slim
WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY --from=frontend-builder /frontend/index.html ./frontend/index.html
COPY --from=frontend-builder /frontend/favicon.png ./frontend/favicon.png
COPY --from=frontend-builder /frontend/dist ./frontend/dist

WORKDIR /app/backend
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-k", "gevent", "--timeout", "600", "-b", "0.0.0.0:5000", "api:app"]
