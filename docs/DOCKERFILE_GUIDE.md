# Dockerfile best-practice guide

Each rule points to a file in this project where it is applied.

1. **Separate build and runtime stages.** Compilers and package managers are needed to build,
   not to run. Copy only the output into the last stage. (`apps/go/Dockerfile`)
2. **Choose the smallest runtime that works.** Static Go binary: `distroless/static`. Java and
   Python need their runtimes: the matching distroless image.
3. **Order layers from least to most often changed.** Copy `requirements.txt` or `go.mod` and
   install dependencies before copying source. A changed layer rebuilds everything after it.
4. **Add a `.dockerignore`.** Ignore everything, then allow what the build needs. This keeps
   `.git`, secrets and local output out of the image and the cache.
5. **Run as a non-root user.** The distroless `:nonroot` images do this.
6. **Use exec-form `ENTRYPOINT`/`CMD`.** `["/taskapi"]` makes the server process 1, so it
   receives stop signals.
7. **Match runtime versions across stages.** Python packages built for 3.13 must run on 3.13.
8. **Keep secrets out of images.** Not in `ENV`, `ARG` or `COPY`; use BuildKit
   `RUN --mount=type=secret`.
9. **Pin base images.** This project uses version tags so it stays readable. For production,
   pin `image:tag@sha256:...` and let a bot propose updates.
10. **Rebuild and rescan regularly.** An image with no findings today can have some next month.
11. **Cache in CI with `mode=max`**, so layers from the build stage are cached too.
12. **Make an SBOM, sign the image, and verify the signature before deploying.**

## Common mistakes
- `COPY . .` before installing dependencies.
- Deleting files in a later `RUN`: they still take space in the earlier layer.
- Assuming smaller means safe. Scan the result.
