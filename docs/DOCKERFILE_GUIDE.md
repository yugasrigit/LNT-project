# Dockerfile best-practice guide

> Draft written with AI help. The project brief asks for a guide written by the students:
> rewrite it in your own words before submitting.

Numbers below are from pipeline run 1 (28 December 2026).

## 1. Use multi-stage builds
Build in one image, run in another, and copy across only the result.

| Language | Single-stage | Multi-stage |
|---|---|---|
| Go | 973.6 MB | 8.5 MB |
| Python | 1130.4 MB | 66.7 MB |
| Java | 415.5 MB | 226.6 MB |

See `apps/go/Dockerfile.single` and `apps/go/Dockerfile`.

## 2. Pick the smallest runtime that works
A static Go program needs no operating-system tools (`distroless/static`). Python and Java need
their runtimes, so their images stay larger. Python uses a slim image. Java uses a jlink runtime on Ubuntu.

## 3. Order layers from rarely changed to often changed
Docker reuses a layer until something before it changes. Copy `requirements.txt` and install
packages before copying code. In Go, compile the libraries before copying the source.

## 4. Add a `.dockerignore`
Ignore everything, then allow only what the build needs. Secrets and junk stay out.

## 5. Do not run as root
Go uses the distroless `:nonroot` image. The Python and Java multi-stage images set `USER 65532:65532` explicitly.

## 6. Use the exec form of `CMD`
`["/taskapi"]` lets the program receive stop signals directly.

## 7. Match versions between stages
Python packages installed with 3.13 must run on 3.13.

## 8. Never put secrets in an image
Not in `ENV`, `ARG` or `COPY`.

## 9. Scan, and do not assume small means safe
Total vulnerabilities fell (Go 1406 to 0, Python 2612 to 291, Java 273 to 66), but Java's
critical or high count rose from 10 to 21.

## 10. Sign and verify
Sign images in CI and deploy by digest only after the signature verifies.

## 11. Pin versions
This project pins CI actions to commits and base images to version tags. For production, pin
base images by digest too.
