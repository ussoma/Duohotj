package io.github.ussoma.duoho;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.print.PrintAttributes;
import android.print.PrintManager;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.ServiceWorkerClient;
import android.webkit.ServiceWorkerController;
import android.widget.FrameLayout;
import android.widget.Toast;

import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

/** Сайти «Дуоҳои саҳеҳ» дар дохили барнома. Матнҳо дар assets ҳам ҳастанд, то бори аввал бе интернет кушода шавад. */
public class MainActivity extends Activity {
    static final String HOST = "ussoma.github.io";
    static final String PATH = "/Duohotj/duoho/";
    static final String HOME = "https://" + HOST + PATH;
    private static final int PICK = 7;

    private FrameLayout root;
    private WebView web;
    private ValueCallback<Uri[]> picker;
    private volatile boolean useBundle;
    private long lastBack;
    private boolean asked;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        root = new FrameLayout(this);
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v, in) -> {
                Insets b = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(b.left, b.top, b.right, b.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        swClient();
        createWeb();
        AudioService.sink = cmd -> runOnUiThread(() -> { if (web != null) web.evaluateJavascript(cmd, null); });
        checkWebView();
    }

    private void createWeb() {
        web = new WebView(this);
        web.setBackgroundColor(Color.TRANSPARENT);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setUserAgentString(s.getUserAgentString() + " DuohoApp/" + BuildConfig.VERSION_NAME);
        if (BuildConfig.DEBUG) WebView.setWebContentsDebuggingEnabled(true);
        web.addJavascriptInterface(new Bridge(), "DuohoApp");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        web.loadUrl(HOME);
    }

    /* ---- нусхаи дохилӣ ---- */
    private boolean offline() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        Network n = cm.getActiveNetwork();
        if (n == null) return true;
        NetworkCapabilities c = cm.getNetworkCapabilities(n);
        return c == null || !c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    private WebResourceResponse bundled(WebResourceRequest r) {
        Uri u = r.getUrl();
        String p = u.getPath();
        if (!"GET".equals(r.getMethod()) || !HOST.equals(u.getHost()) || p == null || !p.startsWith(PATH)) return null;
        if (!useBundle && !offline()) return null;
        String f = p.substring(PATH.length());
        if (f.isEmpty()) f = "index.html";
        String type = f.endsWith(".html") ? "text/html" : f.endsWith(".js") ? "text/javascript" : f.endsWith(".json") ? "application/json" : f.endsWith(".png") ? "image/png" : null;
        if (type == null) return null;
        try {
            InputStream in = getAssets().open("duoho/" + f);
            Map<String, String> h = new HashMap<>();
            h.put("X-Duoho-Bundle", "1");
            h.put("Cache-Control", "no-store");
            return new WebResourceResponse(type, type.equals("image/png") ? null : "utf-8", 200, "OK", h, in);
        } catch (IOException e) {
            return null;
        }
    }

    private void swClient() {
        ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebResourceRequest r) { return bundled(r); }
        });
    }

    private class Client extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if ("https".equals(u.getScheme()) && HOST.equals(u.getHost()) && u.getPath() != null && u.getPath().startsWith(PATH) && !u.getPath().endsWith(".apk")) return false;
            if (r.isForMainFrame()) external(u.toString());
            return true;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) { return bundled(r); }

        @Override
        public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            /* шабака ҳаст, вале интернет не: нусхаи дохилиро мекушоем */
            if (r.isForMainFrame() && !useBundle) { useBundle = true; v.loadUrl(HOME); }
        }

        @Override
        public void onPageFinished(WebView v, String url) {
            getWindow().getDecorView().setBackgroundColor(getColor(R.color.bg));
            if (useBundle) root.postDelayed(() -> useBundle = false, 8000);
        }

        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            root.removeView(v);
            v.destroy();
            AudioService.stop(MainActivity.this);
            createWeb();
            return true;
        }
    }

    private class Chrome extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
            if (picker != null) picker.onReceiveValue(null);
            picker = cb;
            try {
                startActivityForResult(p.createIntent(), PICK);
            } catch (ActivityNotFoundException e) {
                picker = null;
                Toast.makeText(MainActivity.this, R.string.noapp, Toast.LENGTH_LONG).show();
                return false;
            }
            return true;
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK && picker != null) {
            picker.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            picker = null;
        }
    }

    private void external(String url) {
        Uri u = Uri.parse(url);
        String s = u.getScheme();
        if (s == null || !(s.equals("https") || s.equals("http") || s.equals("tg") || s.equals("mailto") || s.equals("tel"))) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.noapp, Toast.LENGTH_LONG).show();
        }
    }

    /* ---- баргаштан ---- */
    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() { back(); }

    private void back() {
        web.evaluateJavascript("(()=>{try{return !!(window.duohoBack&&duohoBack())}catch(e){return false}})()", r -> {
            if ("true".equals(r)) return;
            long now = System.currentTimeMillis();
            if (now - lastBack < 2500) {
                if (AudioService.playing) moveTaskToBack(true); else finish();
            } else {
                lastBack = now;
                Toast.makeText(this, R.string.exit, Toast.LENGTH_SHORT).show();
            }
        });
    }

    @Override
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        setTheme(R.style.App);
        getWindow().getDecorView().setBackgroundColor(getColor(R.color.bg));
        web.dispatchConfigurationChanged(c);
    }

    @Override
    protected void onDestroy() {
        AudioService.stop(this);
        AudioService.sink = null;
        if (web != null) { root.removeView(web); web.destroy(); web = null; }
        super.onDestroy();
    }

    /* WebView-и хеле кӯҳна саҳифаро нодуруст нишон медиҳад */
    private void checkWebView() {
        if (Build.VERSION.SDK_INT < 26) return;
        PackageInfo p = WebView.getCurrentWebViewPackage();
        if (p == null || p.versionName == null) return;
        int major;
        try { major = Integer.parseInt(p.versionName.split("\\.")[0]); } catch (NumberFormatException e) { return; }
        if (major >= 85) return;
        SharedPreferences sp = getSharedPreferences("app", MODE_PRIVATE);
        long now = System.currentTimeMillis();
        if (now - sp.getLong("viewAsk", 0) < 3 * 24 * 3600 * 1000L) return;
        sp.edit().putLong("viewAsk", now).apply();
        String pkg = p.packageName;
        new AlertDialog.Builder(this).setMessage(R.string.oldview)
                .setPositiveButton(R.string.update, (d, w) -> external("https://play.google.com/store/apps/details?id=" + pkg))
                .setNegativeButton(R.string.later, null).show();
    }

    /** Он чи саҳифа аз Android мехоҳад. Танҳо саҳифаи худи мо дар ин WebView кушода мешавад. */
    private class Bridge {
        @JavascriptInterface public int code() { return BuildConfig.VERSION_CODE; }
        @JavascriptInterface public String name() { return BuildConfig.VERSION_NAME; }

        @JavascriptInterface public void share(String title, String text) {
            Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_SUBJECT, title).putExtra(Intent.EXTRA_TEXT, text);
            runOnUiThread(() -> startActivity(Intent.createChooser(i, title)));
        }

        @JavascriptInterface public void open(String url) { runOnUiThread(() -> external(url)); }

        @JavascriptInterface public void print() {
            runOnUiThread(() -> {
                PrintManager pm = (PrintManager) getSystemService(Context.PRINT_SERVICE);
                if (pm != null) pm.print(getString(R.string.app_name), web.createPrintDocumentAdapter(getString(R.string.app_name)), new PrintAttributes.Builder().build());
            });
        }

        @JavascriptInterface public void bars(int r, int g, int b) { runOnUiThread(() -> paintBars(Color.rgb(r, g, b), (r * 299 + g * 587 + b * 114) / 1000 > 140)); }

        @JavascriptInterface public void media(String state, String title, String sub, int pos, int dur) {
            runOnUiThread(() -> {
                if (state.equals("play") && Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED && !asked) {
                    asked = true;
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
                }
                AudioService.update(MainActivity.this, state, title, sub, pos, dur);
            });
        }
    }

    @SuppressWarnings("deprecation")
    private void paintBars(int color, boolean light) {
        root.setBackgroundColor(color);
        getWindow().setStatusBarColor(Build.VERSION.SDK_INT >= 30 ? Color.TRANSPARENT : color);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setNavigationBarColor(Color.TRANSPARENT);
        else if (Build.VERSION.SDK_INT >= 26) getWindow().setNavigationBarColor(color);
        int f = 0;
        if (light) { f |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR; if (Build.VERSION.SDK_INT >= 26) f |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR; }
        if (Build.VERSION.SDK_INT >= 30) {
            int m = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            android.view.WindowInsetsController c = getWindow().getInsetsController();
            if (c != null) c.setSystemBarsAppearance(light ? m : 0, m);
        } else root.setSystemUiVisibility(f);
    }
}
