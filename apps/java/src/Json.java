/** Minimal reader for a flat JSON object such as {"title":"x"}; avoids a third-party library. */
final class Json {
    private final String s;
    private int i;

    private Json(String s) { this.s = s; }

    /** Returns the string value of "title", or null if the body is not a valid flat object. */
    static String title(String body) {
        try {
            return new Json(body).object();
        } catch (IllegalArgumentException | IndexOutOfBoundsException e) {
            return null;
        }
    }

    private String object() {
        String title = null;
        expect('{');
        if (peek() != '}') {
            do {
                String key = string();
                expect(':');
                String value = null;
                if (peek() == '"') value = string();
                else scalar();
                if (key.equals("title")) title = value;
            } while (accept(','));
        }
        expect('}');
        skip();
        if (i != s.length()) throw new IllegalArgumentException("trailing data");
        return title;
    }

    private void skip() { while (i < s.length() && " \t\r\n".indexOf(s.charAt(i)) >= 0) i++; }

    private char peek() { skip(); return s.charAt(i); }

    private boolean accept(char c) {
        if (peek() != c) return false;
        i++;
        return true;
    }

    private void expect(char c) {
        if (!accept(c)) throw new IllegalArgumentException("expected " + c);
    }

    private void scalar() {
        skip();
        int start = i;
        while (i < s.length() && ",} \t\r\n".indexOf(s.charAt(i)) < 0) i++;
        if (!s.substring(start, i).matches("true|false|null|-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?")) {
            throw new IllegalArgumentException("unsupported value");
        }
    }

    private String string() {
        expect('"');
        StringBuilder b = new StringBuilder();
        for (char c = s.charAt(i++); c != '"'; c = s.charAt(i++)) {
            if (c < 0x20) throw new IllegalArgumentException("control character");
            if (c != '\\') { b.append(c); continue; }
            char e = s.charAt(i++);
            switch (e) {
                case '"', '\\', '/' -> b.append(e);
                case 'b' -> b.append('\b');
                case 'f' -> b.append('\f');
                case 'n' -> b.append('\n');
                case 'r' -> b.append('\r');
                case 't' -> b.append('\t');
                case 'u' -> { b.append((char) Integer.parseInt(s.substring(i, i + 4), 16)); i += 4; }
                default -> throw new IllegalArgumentException("bad escape");
            }
        }
        return b.toString();
    }
}
