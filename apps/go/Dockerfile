# Stage 1: build
FROM golang:1.26-trixie AS build
WORKDIR /src
ENV CGO_ENABLED=0
COPY go.mod ./
# Compile the libraries we use first. This slow layer is cached until go.mod changes.
RUN go build net/http encoding/json
COPY *.go ./
RUN go build -ldflags="-s -w" -o /taskapi .

# Stage 2: run (only the program, no tools)
FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /taskapi /taskapi
CMD ["/taskapi"]
