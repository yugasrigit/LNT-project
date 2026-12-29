# Dockerfile guide

This guide looks at the Dockerfiles for our task API in Go, Python and Java. Each language has a single-stage build and a multi-stage build. We use both to compare image size, build time and startup time.

## 1. Keep the build separate

The Go build needs the Go compiler, but the finished API can run as a single executable. In `apps/go/Dockerfile`, the first stage builds that executable. The second stage copies it into a smaller image. The single-stage version keeps the compiler in the image too.

The Python and Java Dockerfiles follow the same idea. Python installs the packages in the build stage. Java compiles the source and creates a runtime with the modules the API needs.

## 2. Choose a runtime that can run the app

Go uses a distroless static image. Python uses a slim Python image so it can run Flask and Gunicorn. Java uses a runtime created with `jlink`, copied into an Ubuntu image. The Java image still includes parts of Ubuntu, so it needs scanning too.

## 3. Put dependency steps before source code

In the Python Dockerfile, we copy `requirements.txt` and install the packages before copying `app.py`. If we only change the app, Docker can reuse the package installation layer. The Java Dockerfile creates the runtime before copying the source for a similar reason.

A cached build can still take longer if fetching the cache costs more time than the work it saves. The cache study records both timings so we can compare them.

## 4. Keep the build context small

The `.dockerignore` files exclude files the build does not need. For example, the Python file allows `app.py` and `requirements.txt`. This also reduces the chance of accidentally sending local files to the build.

## 5. Avoid running as root

The Go image uses the distroless `nonroot` tag. The Python and Java multi-stage Dockerfiles set `USER 65532:65532`. The API listens on port 8080, so it does not need root privileges to bind to a low port.

## 6. Start the program directly

The JSON form of `CMD` or `ENTRYPOINT` starts the program without a shell. This helps the program receive stop signals from Docker. The Go image uses `CMD ["/taskapi"]`.

## 7. Match the Python server settings

Both Python images use Gunicorn with eight threads and preload the app. Keeping the settings the same makes the startup comparison easier to interpret. A smaller image does not always start faster, so we measure startup separately.

## 8. Keep secrets out of the image

Do not copy passwords or tokens into the image. Removing a file in a later layer can leave it in an earlier layer. Use the CI secret settings or pass secrets at runtime when needed.

## 9. Scan both images

The pipeline uses Syft to list packages and Grype to check for known vulnerabilities. Look at the critical and high counts as well as the total. A smaller image can still have a serious finding. Counts can change when the vulnerability database is updated.

## 10. Verify before deploying

The pipeline signs the multi-stage images with Cosign. The deployment script checks the signature before starting an image by digest. The pipeline also tries an unsigned image to check that deployment refuses it.

## 11. Record the versions

The workflow uses commit hashes for its Actions and version tags for the base images. Tags can move when an image is updated. Using a digest for a base image makes it easier to rebuild with exactly the same base later.
