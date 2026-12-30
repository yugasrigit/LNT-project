FROM golang:1.26-trixie AS build
WORKDIR /src
ENV CGO_ENABLED=0
COPY go.mod ./
RUN go build net/http encoding/json
COPY *.go ./
RUN go build -ldflags="-s -w" -o /taskapi .

FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /taskapi /taskapi
CMD ["/taskapi"]
