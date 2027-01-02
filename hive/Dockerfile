FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY cleanup.py backups.py namesync.py main.py topology.py router.py roles.py ui.js index.html style.css icon.png ./
ENV INGRESS=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "main.py"]
