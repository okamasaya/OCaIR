package org.ocair.studio.preview;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.nio.charset.StandardCharsets;

public final class MainActivity extends Activity {
    private ValueCallback<Uri[]> selection;
    private String pending;
    private WebView web;

    private void notice(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    public final class Export {
        @JavascriptInterface public void save(final String json) {
            if (json == null || json.length() > 300000) return;
            runOnUiThread(new Runnable(){ public void run(){
                if (pending != null) return;
                pending = json;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE).setType("application/json")
                    .putExtra(Intent.EXTRA_TITLE, "ocair-templates.json");
                try { startActivityForResult(i, 2); }
                catch (RuntimeException e) { pending = null; notice("保存先を開けません"); }
            }});
        }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        setContentView(web);
        web.setOnApplyWindowInsetsListener(new android.view.View.OnApplyWindowInsetsListener(){ public android.view.WindowInsets onApplyWindowInsets(android.view.View v, android.view.WindowInsets i){
            v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(),
                         i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
            return i;
        }});
        WebSettings settings = web.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setJavaScriptEnabled(true);
        web.addJavascriptInterface(new Export(), "StudioExport");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb,
                                                       FileChooserParams params) {
                if (selection != null) selection.onReceiveValue(null);
                selection = cb;
                String type = "application/json";
                for (String accept : params.getAcceptTypes())
                    if (accept.startsWith("image/")) type = "image/*";
                try {
                    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE).setType(type), 1);
                    return true;
                } catch (RuntimeException e) { selection = null; return false; }
            }
        });
        try (InputStream in = getAssets().open("studio.html")) {
            ByteArrayOutputStream html = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int n;
            while ((n = in.read(buffer)) != -1) html.write(buffer, 0, n);
            web.loadDataWithBaseURL("https://ocair.invalid/", html.toString("UTF-8"),
                                    "text/html", "UTF-8", null);
        } catch (IOException e) { notice("画面を読み込めません"); }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (uri != null && !"content".equals(uri.getScheme())) uri = null;
        if (code == 1 && selection != null) {
            selection.onReceiveValue(uri == null ? null : new Uri[]{uri});
            selection = null;
        }
        if (code == 2 && pending != null) {
            String json = pending;
            pending = null;
            if (uri == null) return;
            try (OutputStream out = getContentResolver().openOutputStream(uri,"wt")) {
                out.write(json.getBytes(StandardCharsets.UTF_8));
            } catch (IOException | RuntimeException e) { notice("保存に失敗しました"); return; }
            notice("見本を保存しました");
        }
    }
}
