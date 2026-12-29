import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.util.Map;
import java.util.concurrent.ConcurrentSkipListMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Task REST API in Java. */
public class TaskApi {
    static final Map<Integer, String> tasks = new ConcurrentSkipListMap<>(); // id -> task as JSON
    static int nextId = 1;

    // Accepts a body like {"title":"some text"}
    static final Pattern BODY = Pattern.compile(
        "\\s*\\{\\s*\"title\"\\s*:\\s*\"((?:[^\"\\\\\\x00-\\x1f]|\\\\[\"\\\\/bfnrt]|\\\\u[0-9a-fA-F]{4})*+)\"\\s*}\\s*");

    public static void main(String[] args) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);
        server.createContext("/", TaskApi::handle);
        server.start(); // handles one request at a time
    }

    static void handle(HttpExchange request) throws IOException {
        String method = request.getRequestMethod();
        String path = request.getRequestURI().getPath();

        if (method.equals("GET") && path.equals("/health")) {
            send(request, 200, "{\"status\":\"ok\"}");
        } else if (method.equals("GET") && path.equals("/api/tasks")) {
            send(request, 200, "[" + String.join(",", tasks.values()) + "]");
        } else if (method.equals("POST") && path.equals("/api/tasks")) {
            addTask(request);
        } else if (path.matches("/api/tasks/\\d{1,9}")) {
            int id = Integer.parseInt(path.substring("/api/tasks/".length()));
            if (method.equals("GET") && tasks.containsKey(id)) {
                send(request, 200, tasks.get(id));
            } else if (method.equals("DELETE") && tasks.remove(id) != null) {
                send(request, 204, "");
            } else {
                send(request, 404, "{\"error\":\"not found\"}");
            }
        } else {
            send(request, 404, "{\"error\":\"not found\"}");
        }
    }

    static void addTask(HttpExchange request) throws IOException {
        byte[] bytes = request.getRequestBody().readNBytes(4097);
        Matcher body = BODY.matcher(new String(bytes, "UTF-8"));
        if (bytes.length > 4096 || !body.matches() || body.group(1).replaceAll("\\\\[bfnrt]", "").isBlank()) {
            send(request, 400, "{\"error\":\"title is required\"}");
            return;
        }
        int id = nextId++;
        String task = "{\"id\":" + id + ",\"title\":\"" + body.group(1) + "\"}";
        tasks.put(id, task);
        send(request, 201, task);
    }

    static void send(HttpExchange request, int status, String text) throws IOException {
        byte[] bytes = text.getBytes("UTF-8");
        request.getResponseHeaders().set("Content-Type", "application/json");
        request.sendResponseHeaders(status, status == 204 ? -1 : bytes.length);
        if (status != 204) request.getResponseBody().write(bytes);
        request.close();
    }
}
