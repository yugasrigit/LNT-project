# Stage 1: build
FROM golang:1.26-trixie AS build
WORKDIR /src
COPY go.mod ./
COPY *.go ./
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o /taskapi .

# Stage 2: run (only the program, no tools)
FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /taskapi /taskapi
CMD ["/taskapi"]
