package org.digloq.spot.preview;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.view.*;
import android.widget.Toast;
public final class MainActivity extends Activity{
 private WebView web;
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
  web.setWebViewClient(new WebViewClient(){
   public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}
  });
  web.setWebChromeClient(new WebChromeClient(){
   public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams params){
    if(pending!=null){cb.onReceiveValue(null);return true;}
    pending=cb;
    Intent pick=new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE)
     .putExtra(Intent.EXTRA_LOCAL_ONLY,true).putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"image/jpeg","image/png","image/webp"});
    try{startActivityForResult(pick,7);}catch(RuntimeException ex){pending=null;cb.onReceiveValue(null);Toast.makeText(MainActivity.this,"画像を開けません",Toast.LENGTH_LONG).show();}
    return true;
   }
  });
  setContentView(web);
  web.loadUrl("file:///android_asset/index.html");
 }
 protected void onActivityResult(int code,int result,Intent data){
  super.onActivityResult(code,result,data);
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
