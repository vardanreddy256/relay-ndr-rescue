FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /state && chown 10001 /state
COPY *.py index.html brands.json ./
ENV DB=/state/rescue.db PYTHONDONTWRITEBYTECODE=1
USER 10001
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8080","--no-access-log"]
