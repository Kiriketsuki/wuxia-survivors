package dev.kiriketsuki.wuxiasurvivors;

import android.app.Activity;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.media.AudioManager;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.ViewGroup;
import android.view.ViewTreeObserver;
import android.webkit.WebView;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.window.OnBackInvokedDispatcher;

/** The only screen of the app. It owns the WebView and its life cycle. */
public final class MainActivity extends Activity implements GameWebView.Host {
    private static final String TAG = "WuxiaShell";

    /** The build target es2022 needs Chromium 94. */
    private static final int OLDEST_WEBVIEW = 94;
    /** The splash goes away after this time, even if the page still loads. */
    private static final long SPLASH_LIMIT_MS = 2500;
    /** A renderer that dies this often in this time will not recover. */
    private static final int MAX_CRASHES = 3;
    private static final long CRASH_WINDOW_MS = 60_000;

    private FrameLayout stage;
    /** Null after the shell gives up and shows a message. */
    private GameWebView web;
    private boolean resumed;
    private boolean firstPageReady;
    private int crashes;
    private long firstCrashAt;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        ScreenSetup.prepare(this);
        stage = new FrameLayout(this);
        stage.setBackgroundColor(getColor(R.color.stage));
        setContentView(stage);
        ScreenSetup.hideBars(getWindow());
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }
        int problem = webViewProblem();
        if (problem != 0) {
            showMessage(problem);
            return;
        }
        boolean debuggable = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        WebView.setWebContentsDebuggingEnabled(debuggable);
        holdSplash();
        openGame();
    }

    /** Returns a string resource, or 0 when the WebView can run the game. */
    private static int webViewProblem() {
        PackageInfo provider = WebView.getCurrentWebViewPackage();
        if (provider == null) return R.string.webview_missing;
        Log.i(TAG, "WebView " + provider.packageName + " " + provider.versionName);
        try {
            int major = Integer.parseInt(provider.versionName.split("\\.")[0]);
            return major < OLDEST_WEBVIEW ? R.string.webview_old : 0;
        } catch (RuntimeException unknownFormat) {
            // Some vendors use their own version names. The page can still run, so try it.
            Log.w(TAG, "Unknown WebView version format", unknownFormat);
            return 0;
        }
    }

    private void openGame() {
        web = new GameWebView(this, this);
        stage.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.requestFocus();
        web.loadUrl(AssetServer.START_URL);
        if (!resumed) web.onPause();
    }

    private void closeGame() {
        if (web == null) return;
        stage.removeView(web);
        web.destroy();
        web = null;
    }

    private void showMessage(int text) {
        closeGame();
        firstPageReady = true;
        TextView message = new TextView(this);
        message.setText(text);
        message.setTextColor(getColor(R.color.message_text));
        message.setTextSize(18);
        message.setGravity(Gravity.CENTER);
        int pad = Math.round(32 * getResources().getDisplayMetrics().density);
        message.setPadding(pad, pad, pad, pad);
        stage.addView(message);
    }

    /** Keeps the system splash on screen until the page loads, so no empty frame shows. */
    private void holdSplash() {
        if (Build.VERSION.SDK_INT < 31) return;
        long limit = SystemClock.uptimeMillis() + SPLASH_LIMIT_MS;
        stage.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener() {
            @Override
            public boolean onPreDraw() {
                if (!firstPageReady && SystemClock.uptimeMillis() < limit) return false;
                stage.getViewTreeObserver().removeOnPreDrawListener(this);
                return true;
            }
        });
    }

    @Override
    public void onPageReady() {
        firstPageReady = true;
        stage.invalidate();
    }

    @Override
    public void onRendererGone(GameWebView dead, boolean crashed) {
        Log.e(TAG, crashed ? "The renderer crashed" : "The system stopped the renderer");
        if (dead != web) return;
        closeGame();
        if (tooManyCrashes()) {
            showMessage(R.string.renderer_failed);
        } else {
            openGame();
        }
    }

    private boolean tooManyCrashes() {
        long now = SystemClock.elapsedRealtime();
        if (crashes == 0 || now - firstCrashAt > CRASH_WINDOW_MS) {
            crashes = 0;
            firstCrashAt = now;
        }
        crashes++;
        return crashes >= MAX_CRASHES;
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumed = true;
        ScreenSetup.hideBars(getWindow());
        if (web == null) return;
        web.resumeTimers();
        web.onResume();
    }

    /** onPause makes the page hidden first. pauseTimers then stops the timers, and events still arrive. */
    @Override
    protected void onPause() {
        resumed = false;
        if (web != null) {
            web.onPause();
            web.pauseTimers();
        }
        super.onPause();
    }

    /** The message tells the player to open the game again, so the next start must be a fresh one. */
    @Override
    protected void onStop() {
        super.onStop();
        if (web == null) finish();
    }

    @Override
    protected void onDestroy() {
        // pauseTimers is global for the process. A new activity in this process needs running timers.
        if (web != null) web.resumeTimers();
        closeGame();
        super.onDestroy();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) ScreenSetup.hideBars(getWindow());
    }

    /** Android 12 and older still call this. Newer versions use the callback from onCreate. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        handleBack();
    }

    private void handleBack() {
        if (web == null) {
            finish();
            return;
        }
        web.askBack(handled -> {
            if (!handled) moveTaskToBack(true);
        });
    }
}
