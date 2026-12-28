# Stage 1: install packages
FROM python:3.13-slim-trixie AS build
WORKDIR /app
# Copy the package list first so this layer is cached.
COPY requirements.txt ./
RUN pip install --no-cache-dir --target=deps -r requirements.txt
COPY app.py ./

# Stage 2: run
FROM gcr.io/distroless/python3-debian13:nonroot
WORKDIR /app
COPY --from=build /app ./
ENV PYTHONPATH=/app/deps
ENTRYPOINT ["/usr/bin/python3", "-m", "gunicorn"]
CMD ["--bind", "0.0.0.0:8080", "--threads", "8", "--no-control-socket", "--worker-tmp-dir", "/dev/shm", "app:app"]
