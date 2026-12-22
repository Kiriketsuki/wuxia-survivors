package dev.kiriketsuki.wuxiasurvivors;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Rect;
import android.os.Build;
import android.util.Log;
import android.view.DisplayCutout;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.util.List;
import java.util.function.Consumer;

/** A WebView that behaves like a game surface and not like a browser. */
@SuppressLint("ViewConstructor")
final class GameWebView extends WebView {
    private static final String TAG = "WuxiaShell";

    /** What the activity needs to know about the page. */
    interface Host {
        void onPageReady();

        void onRendererGone(GameWebView dead, boolean crashed);
    }

    /**
     * The upper part of each side stays free for the system Back swipe.
     * In full screen the first swipe there shows the system bars, and the second one is Back.
     */
    private static final float BACK_SWIPE_ZONE = 0.35f;
    /** A page that hangs must not swallow the Back action. */
    private static final long BACK_ANSWER_MS = 700;

    /** Insets can arrive a moment after the page. */
    private static final long CUTOUT_GRACE_MS = 250;
    /** Measures the inset on a short-lived element, because env() has no direct script access. */
    private static final String SAFE_TOP_SCRIPT = """
            (() => {
              const probe = document.createElement('div');
              probe.style.cssText = 'position:fixed;visibility:hidden;padding-top:env(safe-area-inset-top)';
              document.documentElement.append(probe);
              const top = parseFloat(getComputedStyle(probe).paddingTop);
              probe.remove();
              return Math.ceil(top);
            })()
            """;

    // preventDefault only works on a cancelable event. dispatchEvent then returns false.
    private static final String BACK_SCRIPT =
            "!window.dispatchEvent(new Event('hardwareback', { cancelable: true }))";

    /**
     * A lost WebGL context leaves a black canvas. A page that calls preventDefault repairs itself, and
     * the shell waits for it. In all other cases a reload is the only way back. The save is in localStorage.
     */
    private static final String CONTEXT_GUARD = """
            window.addEventListener('webglcontextlost', (event) => {
              const lost = () => event.target.isConnected
                && (event.target.getContext('webgl2')?.isContextLost() ?? false);
              setTimeout(() => {
                if (!event.defaultPrevented) location.reload();
                else setTimeout(() => { if (lost()) location.reload(); }, 5000);
              }, 0);
            }, true);
            """;

    private boolean pageReady;
    private boolean cutoutChecked;

    GameWebView(Context context, Host host) {
        super(context);
        applySettings();
        applyViewRules();
        setWebChromeClient(new WebChromeClient());
        setWebViewClient(new Client(new AssetServer(context.getAssets()), host));
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void applySettings() {
        WebSettings s = getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setUseWideViewPort(true);
        // The font size setting of the phone must not break the game layout.
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        // Safe Browsing needs the network, and this app has none.
        s.setSafeBrowsingEnabled(false);
        // A background renderer keeps its priority, so a short phone call does not end a run.
        setRendererPriorityPolicy(RENDERER_PRIORITY_IMPORTANT, false);
    }

    private void applyViewRules() {
        setBackgroundColor(Color.BLACK);
        setOverScrollMode(View.OVER_SCROLL_NEVER);
        setVerticalScrollBarEnabled(false);
        setHorizontalScrollBarEnabled(false);
        setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        // A listener that takes the long press stops text selection and the context menu.
        setOnLongClickListener(v -> true);
        setHapticFeedbackEnabled(false);
        if (Build.VERSION.SDK_INT >= 35) {
            setRequestedFrameRate(View.REQUESTED_FRAME_RATE_CATEGORY_HIGH);
        }
    }

    /** A thumb drag that starts at the screen side must move the hero and not show the system bars. */
    @Override
    protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        super.onSizeChanged(w, h, oldW, oldH);
        if (Build.VERSION.SDK_INT >= 29) {
            setSystemGestureExclusionRects(List.of(new Rect(0, Math.round(h * BACK_SWIPE_ZONE), w, h)));
        }
    }

    /**
     * In about one of 50 cold starts the WebView (seen with version 124) loses the cutout insets.
     * env(safe-area-inset-top) then stays 0, and the game draws its top row below the camera.
     * New insets from the window do not repair this, but a reload does. The splash normally covers
     * the screen at this time, and the check runs only once, so it cannot end a run.
     */
    private void checkCutout(Runnable ready, boolean lastTry) {
        cutoutChecked = true;
        if (!hasTopCutout()) {
            ready.run();
            return;
        }
        evaluateJavascript(SAFE_TOP_SCRIPT, top -> {
            if (!"0".equals(top)) {
                ready.run();
            } else if (lastTry) {
                Log.w(TAG, "The page has no cutout insets, so it loads again");
                reload();
            } else {
                postDelayed(() -> checkCutout(ready, true), CUTOUT_GRACE_MS);
            }
        });
    }

    private boolean hasTopCutout() {
        if (Build.VERSION.SDK_INT < 28) return false;
        WindowInsets insets = getRootWindowInsets();
        DisplayCutout cutout = insets == null ? null : insets.getDisplayCutout();
        return cutout != null && cutout.getSafeInsetTop() > 0;
    }

    /** Asks the page about Back. The answer is true when the page handled it. */
    void askBack(Consumer<Boolean> answer) {
        if (!pageReady) {
            answer.accept(false);
            return;
        }
        boolean[] answered = {false};
        Consumer<Boolean> once = handled -> {
            if (answered[0]) return;
            answered[0] = true;
            answer.accept(handled);
        };
        evaluateJavascript(BACK_SCRIPT, result -> once.accept("true".equals(result)));
        postDelayed(() -> once.accept(false), BACK_ANSWER_MS);
    }

    private final class Client extends WebViewClient {
        private final AssetServer server;
        private final Host host;

        Client(AssetServer server, Host host) {
            this.server = server;
            this.host = host;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            return server.answer(request);
        }

        /** The game never leaves its own page. */
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return !AssetServer.owns(request.getUrl());
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            pageReady = true;
            view.evaluateJavascript(CONTEXT_GUARD, null);
            if (cutoutChecked) host.onPageReady();
            else checkCutout(host::onPageReady, false);
        }

        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            pageReady = false;
            host.onRendererGone(GameWebView.this, detail.didCrash());
            return true;
        }
    }
}
