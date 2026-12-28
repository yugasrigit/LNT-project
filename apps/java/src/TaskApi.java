import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentSkipListMap;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Task REST API (Java, JDK built-in HTTP server). */
public class TaskApi {
    record Task(int id, String title, boolean done) {
        String json() {
            return "{\"id\":" + id + ",\"title\":" + quote(title) + ",\"done\":" + done + "}";
        }
    }

    static final ConcurrentSkipListMap<Integer, Task> TASKS = new ConcurrentSkipListMap<>();
    static final AtomicInteger NEXT_ID = new AtomicInteger(1);
    static final Pattern ITEM = Pattern.compile("/api/tasks/(\\d{1,9})");

    public static void main(String[] args) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);
        server.createContext("/", TaskApi::handle);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
    }

    static void handle(HttpExchange ex) throws IOException {
        try (ex) {
            String method = ex.getRequestMethod();
            String path = ex.getRequestURI().getPath();
            Matcher item = ITEM.matcher(path);
            if (path.equals("/health") && method.equals("GET")) {
                send(ex, 200, "{\"status\":\"ok\"}");
            } else if (path.equals("/api/tasks") && method.equals("GET")) {
                List<String> out = new ArrayList<>();
                TASKS.values().forEach(t -> out.add(t.json()));
                send(ex, 200, "[" + String.join(",", out) + "]");
            } else if (path.equals("/api/tasks") && method.equals("POST")) {
                create(ex);
            } else if (item.matches() && method.equals("GET")) {
                Task t = TASKS.get(Integer.parseInt(item.group(1)));
                if (t == null) send(ex, 404, "{\"error\":\"not found\"}");
                else send(ex, 200, t.json());
            } else if (item.matches() && method.equals("DELETE")) {
                if (TASKS.remove(Integer.parseInt(item.group(1))) == null) {
                    send(ex, 404, "{\"error\":\"not found\"}");
                } else {
                    ex.sendResponseHeaders(204, -1);
                }
            } else {
                send(ex, 404, "{\"error\":\"not found\"}");
            }
        }
    }

    static void create(HttpExchange ex) throws IOException {
        byte[] raw = ex.getRequestBody().readNBytes(4097);
        String title = raw.length > 4096 ? null : Json.title(new String(raw, StandardCharsets.UTF_8));
        if (title == null || title.isBlank()) {
            send(ex, 400, "{\"error\":\"title is required\"}");
            return;
        }
        Task t = new Task(NEXT_ID.getAndIncrement(), title, false);
        TASKS.put(t.id(), t);
        send(ex, 201, t.json());
    }

    static void send(HttpExchange ex, int code, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().set("Content-Type", "application/json");
        ex.sendResponseHeaders(code, bytes.length);
        ex.getResponseBody().write(bytes);
    }

    static String quote(String s) {
        StringBuilder b = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 0x20) b.append(String.format("\\u%04x", (int) c));
            else b.append(c);
        }
        return b.append('"').toString();
    }
}
