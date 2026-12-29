# Stage 1: install packages
FROM python:3.13-slim-trixie AS build
WORKDIR /app
# Copy the package list first so this layer is cached.
COPY requirements.txt ./
RUN pip install --no-cache-dir --target=deps -r requirements.txt
COPY app.py ./
RUN python -m compileall -q /app

# Stage 2: run
FROM python:3.13-slim-trixie
WORKDIR /app
COPY --from=build /app ./
ENV PYTHONPATH=/app/deps
USER 65532:65532
ENTRYPOINT ["python", "-m", "gunicorn"]
CMD ["--bind", "0.0.0.0:8080", "--preload", "--threads", "8", "--no-control-socket", "--worker-tmp-dir", "/dev/shm", "app:app"]
