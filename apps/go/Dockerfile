FROM golang:1.26-trixie AS build
WORKDIR /src
# Dependency manifest first, so this layer is reused when only code changes.
# (Add go.sum to this line once the project has third-party modules.)
COPY go.mod ./
RUN go mod download
COPY *.go ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/taskapi .

FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /out/taskapi /taskapi
EXPOSE 8080
USER nonroot
ENTRYPOINT ["/taskapi"]
