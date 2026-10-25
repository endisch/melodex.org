FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MELODEX_HOSTED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 melodex
COPY --chown=melodex:melodex . .
RUN mkdir -p /app/runtime && chown melodex:melodex /app/runtime
USER melodex
EXPOSE 8080
ENV PORT=8080
CMD ["python", "server.py"]
