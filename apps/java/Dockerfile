FROM eclipse-temurin:25-jdk-noble AS build
WORKDIR /app
RUN jlink --add-modules java.base,jdk.httpserver --strip-debug --no-header-files --no-man-pages --compress=zip-6 --output /runtime
COPY src ./src
RUN javac -d out src/TaskApi.java && jar --create --file app.jar --main-class TaskApi -C out .

FROM ubuntu:noble
WORKDIR /app
COPY --from=build /runtime /opt/java
COPY --from=build /app/app.jar ./
USER 65532:65532
ENTRYPOINT ["/opt/java/bin/java", "-jar", "app.jar"]
