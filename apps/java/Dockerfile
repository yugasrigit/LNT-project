# Stage 1: compile
FROM eclipse-temurin:25-jdk AS build
WORKDIR /app
COPY src ./src
RUN javac -d out src/TaskApi.java && jar --create --file app.jar --main-class TaskApi -C out .

# Stage 2: run (Java runtime only)
FROM gcr.io/distroless/java25-debian13:nonroot
WORKDIR /app
COPY --from=build /app/app.jar ./
CMD ["app.jar"]
