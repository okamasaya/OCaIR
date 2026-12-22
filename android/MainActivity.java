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

    private boolean removeCapture(){
        File f=ShotProvider.file(this);
        return !f.exists() || f.delete() || !f.exists();
    }
    private void report(boolean ok){
        web.evaluateJavascript("window.savedText("+ok+")",null);
    }
    public final class Export {
        @JavascriptInterface public void saveText(final String value){
            runOnUiThread(new Runnable(){public void run(){
                if(pending!=null || value==null){report(false);return;}
                pending=value;
                Intent output=new Intent(Intent.ACTION_CREATE_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE).setType("text/plain")
                    .putExtra(Intent.EXTRA_TITLE,"OCaIR.txt");
                try{startActivityForResult(output,4);}
                catch(RuntimeException e){pending=null;report(false);}
            }});
        }
        @JavascriptInterface public boolean consumed() { return removeCapture(); }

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
        if(!removeCapture()) notice("一時ファイルを削除できません");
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
                    if(params.isCaptureEnabled() && type.equals("image/*")){
                        if(!removeCapture()) throw new IllegalStateException();
                        Intent shot=new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE);
                        shot.putExtra(android.provider.MediaStore.EXTRA_OUTPUT,ShotProvider.URI);
                        shot.setClipData(android.content.ClipData.newRawUri("photo",ShotProvider.URI));
                        shot.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                        startActivityForResult(shot,3);
                        return true;
                    }
                    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE).setType(type), 1);
                    return true;
                } catch (RuntimeException e) { selection = null; notice("カメラまたはファイル選択を開けません"); cb.onReceiveValue(null); return true; }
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
        if(code==3){
            revokeUriPermission(ShotProvider.URI,Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            File file=ShotProvider.file(this);
            boolean ok=result==RESULT_OK && file.length()>0 && selection!=null;
            if(!ok){
                if(!removeCapture()) notice("一時ファイルを削除できません");
                if(result==RESULT_OK) notice("撮影画像を取得できません。画像を選択してください");
            }
            if(selection!=null) selection.onReceiveValue(ok?new Uri[]{ShotProvider.URI}:null);
            selection=null;
            return;
        }
        if (code == 1 && selection != null) {
            selection.onReceiveValue(uri == null ? null : new Uri[]{uri});
            selection = null;
        }
        if ((code == 2 || code == 4) && pending != null) {
            String json = pending;
            pending = null;
            if (uri == null) {if(code==4)report(false);return;}
            try (OutputStream out = getContentResolver().openOutputStream(uri,"wt")) {
                out.write(json.getBytes(StandardCharsets.UTF_8));
            } catch (IOException | RuntimeException e) { if(code==4)report(false);notice("保存に失敗しました"); return; }
            if(code==4)report(true);else notice("見本を保存しました");
        }
    }
}
