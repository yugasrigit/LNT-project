# Builder and runtime must use the same Python minor version (3.13 on Debian 13).
FROM python:3.13-slim-trixie AS build
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --target=/app/deps -r requirements.txt
COPY app.py ./

FROM gcr.io/distroless/python3-debian13:nonroot
WORKDIR /app
COPY --from=build /app/deps ./deps
COPY --from=build /app/app.py ./
ENV PYTHONPATH=/app/deps PYTHONUNBUFFERED=1
EXPOSE 8080
USER nonroot
ENTRYPOINT ["/usr/bin/python3", "-m", "gunicorn"]
CMD ["--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "8", "--worker-tmp-dir", "/dev/shm", "--no-control-socket", "app:app"]
