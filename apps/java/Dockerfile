FROM eclipse-temurin:25-jdk AS build
WORKDIR /app
COPY src ./src
RUN javac -d out src/*.java && jar --create --file app.jar --main-class TaskApi -C out .

FROM gcr.io/distroless/java25-debian13:nonroot
WORKDIR /app
COPY --from=build /app/app.jar ./
EXPOSE 8080
USER nonroot
# The distroless Java entrypoint is already "java -jar".
CMD ["app.jar"]
