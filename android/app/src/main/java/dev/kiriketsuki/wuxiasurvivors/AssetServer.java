package dev.kiriketsuki.wuxiasurvivors;

import android.content.res.AssetManager;
import android.net.Uri;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;
import java.util.Map;

/**
 * Answers every request of the page from the APK assets.
 * The page needs an https origin, because file:// blocks ES modules, fetch and a stable localStorage.
 */
final class AssetServer {
    /** Google reserves this host for app assets, so it can never be a real site. */
    private static final String HOST = "appassets.androidplatform.net";
    static final String START_URL = "https://" + HOST + "/index.html";

    private static final String ROOT = "web";
    private static final String BINARY = "application/octet-stream";

    private static final Map<String, String> MIME = Map.ofEntries(
            Map.entry("html", "text/html"),
            Map.entry("js", "text/javascript"),
            Map.entry("mjs", "text/javascript"),
            Map.entry("css", "text/css"),
            Map.entry("json", "application/json"),
            Map.entry("map", "application/json"),
            Map.entry("txt", "text/plain"),
            Map.entry("svg", "image/svg+xml"),
            Map.entry("webp", "image/webp"),
            Map.entry("png", "image/png"),
            Map.entry("jpg", "image/jpeg"),
            Map.entry("ico", "image/x-icon"),
            Map.entry("woff2", "font/woff2"),
            Map.entry("woff", "font/woff"),
            Map.entry("ttf", "font/ttf"),
            Map.entry("wasm", "application/wasm"),
            Map.entry("ogg", "audio/ogg"),
            Map.entry("mp3", "audio/mpeg"),
            Map.entry("m4a", "audio/mp4"),
            Map.entry("wav", "audio/wav"));

    private final AssetManager assets;

    AssetServer(AssetManager assets) {
        this.assets = assets;
    }

    static boolean owns(Uri url) {
        return "https".equals(url.getScheme()) && HOST.equals(url.getHost());
    }

    /** Never returns null for http and https. A null answer sends the WebView to the network. */
    WebResourceResponse answer(WebResourceRequest request) {
        Uri url = request.getUrl();
        String scheme = url.getScheme();
        if ("data".equals(scheme) || "blob".equals(scheme)) return null;
        if (!owns(url)) return notFound();
        String path = assetPath(url);
        try {
            return found(path, assets.open(path, AssetManager.ACCESS_STREAMING));
        } catch (IOException missing) {
            // A missing file is a normal answer for a web server. The page sees a 404.
            return notFound();
        }
    }

    private static String assetPath(Uri url) {
        String path = url.getPath();
        if (path == null || path.isEmpty() || path.equals("/")) return ROOT + "/index.html";
        return ROOT + path;
    }

    private static WebResourceResponse found(String path, InputStream body) {
        String extension = path.substring(path.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT);
        String mime = MIME.getOrDefault(extension, BINARY);
        String charset = isText(mime) ? "utf-8" : null;
        // An app update changes files under the same names, so the WebView must not keep old ones.
        return new WebResourceResponse(mime, charset, 200, "OK", Map.of("Cache-Control", "no-cache"), body);
    }

    private static boolean isText(String mime) {
        return mime.startsWith("text/") || mime.endsWith("json") || mime.endsWith("xml");
    }

    private static WebResourceResponse notFound() {
        InputStream empty = new ByteArrayInputStream(new byte[0]);
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", Map.of(), empty);
    }
}
