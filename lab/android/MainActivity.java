package org.digloq.lab.preview;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.view.*;
import android.widget.Toast;
public final class MainActivity extends Activity{
 private WebView web;
 private static final String PAGE="https://lab.invalid/index.html";
 private byte[] output;
 private void note(String message){Toast.makeText(this,message,Toast.LENGTH_LONG).show();}
 public final class Files {
  @JavascriptInterface public void save(String name,String encoded){
   if(!name.matches("[a-zA-Z0-9_-]{1,80}[.](csv|json|png)")||encoded.length()>24000000){
    runOnUiThread(()->note("保存形式またはサイズを確認してください"));return;
   }
   final byte[] bytes;
   try{bytes=android.util.Base64.decode(encoded,android.util.Base64.DEFAULT);}
   catch(IllegalArgumentException e){return;}
   runOnUiThread(()->{
    if(isDestroyed()||isFinishing())return;
    if(output!=null){note("保存中です");return;}
    output=bytes;
    String mime=name.endsWith(".csv")?"text/csv":name.endsWith(".png")?"image/png":"application/json";
    try{startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT)
     .addCategory(Intent.CATEGORY_OPENABLE).setType(mime).putExtra(Intent.EXTRA_TITLE,name)
     .putExtra(Intent.EXTRA_LOCAL_ONLY,true),8);}
    catch(RuntimeException e){output=null;note("保存先を開けません");}
   });
  }
 }
 private ValueCallback<Uri[]> pending;
 protected void onCreate(Bundle bundle){
  super.onCreate(bundle);
  getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
  web=new WebView(this);
  web.setSaveEnabled(false);
  web.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener(){public WindowInsets onApplyWindowInsets(View v,WindowInsets i){
   v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());
   return i;}
  });
  WebSettings cfg=web.getSettings();
  cfg.setJavaScriptEnabled(true);
  cfg.setDomStorageEnabled(false);
  cfg.setCacheMode(WebSettings.LOAD_NO_CACHE);
  cfg.setBlockNetworkLoads(true);
  cfg.setAllowFileAccess(false);
  cfg.setAllowContentAccess(true);
  cfg.setAllowFileAccessFromFileURLs(false);
  cfg.setAllowUniversalAccessFromFileURLs(false);
  web.addJavascriptInterface(new Files(),"LabFiles");
  web.setWebViewClient(new WebViewClient(){
   public WebResourceResponse shouldInterceptRequest(WebView view,WebResourceRequest req){
    if(PAGE.equals(req.getUrl().toString())&&req.isForMainFrame()){
     try{return new WebResourceResponse("text/html","UTF-8",getAssets().open("index.html"));}
     catch(java.io.IOException ignored){}
    }
    return new WebResourceResponse("text/plain","UTF-8",null);
   }
   public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return !PAGE.equals(r.getUrl().toString())&&!r.getUrl().toString().equals("about:srcdoc");}
  });
  web.setWebChromeClient(new WebChromeClient(){
   public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams params){
    if(pending!=null){cb.onReceiveValue(null);return true;}
    pending=cb;
    Intent pick=new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE)
     .putExtra(Intent.EXTRA_LOCAL_ONLY,true).putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"image/jpeg","image/png","image/webp"});
    for(String type:params.getAcceptTypes())if(type.contains("json")){
     pick.removeExtra(Intent.EXTRA_MIME_TYPES);
     pick.setType("*/*");break;
    }
    try{startActivityForResult(pick,7);}catch(RuntimeException ex){pending=null;cb.onReceiveValue(null);Toast.makeText(MainActivity.this,"ファイルを開けません",Toast.LENGTH_LONG).show();}
    return true;
   }
  });
  setContentView(web);
  web.loadUrl(PAGE);
 }
 protected void onActivityResult(int code,int result,Intent data){
  super.onActivityResult(code,result,data);
  if(code==8&&output!=null){
   byte[] bytes=output;output=null;
   Uri dest=result==RESULT_OK&&data!=null?data.getData():null;
   if(dest==null||!"content".equals(dest.getScheme())){note("保存を中止しました");return;}
   new Thread(()->{
    try(java.io.OutputStream out=getContentResolver().openOutputStream(dest,"wt")){
     out.write(bytes);
    }catch(Exception e){runOnUiThread(()->note("保存に失敗しました"));return;}
    runOnUiThread(()->note("保存しました"));
   }).start();
  }
  if(code==7&&pending!=null){
   Uri uri=result==RESULT_OK&&data!=null?data.getData():null;
   ValueCallback<Uri[]> cb=pending;pending=null;
   cb.onReceiveValue(uri!=null&&"content".equals(uri.getScheme())?new Uri[]{uri}:null);
  }
 }
 protected void onDestroy(){
  if(pending!=null){pending.onReceiveValue(null);pending=null;}
  web.destroy();super.onDestroy();
 }
}
