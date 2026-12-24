package com.shortsstudio.clipforge;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import android.webkit.ValueCallback;
import android.content.Intent;
import android.net.Uri;
import android.widget.*;
import android.view.View;
import android.graphics.Color;

public class MainActivity extends Activity {
    private WebView web;
    private ValueCallback<Uri[]> uploadCallback;
    private static final int PICK_FILE = 42;
    private static final String PREFS = "clipforge";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        String saved = getPreferences(0).getString("server", "");
        if (saved.isEmpty()) showSetup(); else open(saved);
    }
    private void showSetup() {
        LinearLayout box = new LinearLayout(this); box.setOrientation(1); box.setPadding(36, 60, 36, 36); box.setBackgroundColor(Color.rgb(12,16,25));
        TextView title = new TextView(this); title.setText("ClipForge"); title.setTextSize(30); title.setTextColor(Color.WHITE); box.addView(title);
        TextView info = new TextView(this); info.setText("Connect to your ClipForge server. Deploy the web backend first, then paste its HTTPS address here."); info.setTextColor(Color.LTGRAY); info.setPadding(0,20,0,20); box.addView(info);
        EditText url = new EditText(this); url.setSingleLine(true); url.setHint("https://your-clipforge-server.onrender.com"); url.setTextColor(Color.WHITE); url.setHintTextColor(Color.GRAY); box.addView(url);
        Button go = new Button(this); go.setText("Connect"); box.addView(go);
        setContentView(box);
        go.setOnClickListener(v -> { String value=url.getText().toString().trim(); if(!value.startsWith("https://")){url.setError("Use an HTTPS server address");return;} getPreferences(0).edit().putString("server",value).apply(); open(value); });
    }
    private void open(String address) {
        web = new WebView(this); web.setBackgroundColor(Color.rgb(12,16,25)); web.getSettings().setJavaScriptEnabled(true); web.getSettings().setDomStorageEnabled(true); web.getSettings().setAllowFileAccess(false); web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if(uploadCallback!=null) uploadCallback.onReceiveValue(null); uploadCallback=callback;
                Intent intent=params.createIntent(); try { startActivityForResult(intent,PICK_FILE); } catch(Exception e){ uploadCallback=null; return false; } return true;
            }
        }); setContentView(web); web.loadUrl(address);
    }
    @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){ super.onActivityResult(requestCode,resultCode,data); if(requestCode==PICK_FILE && uploadCallback!=null){ uploadCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode,data)); uploadCallback=null; } }
    @Override public void onBackPressed(){ if(web!=null && web.canGoBack()) web.goBack(); else super.onBackPressed(); }
}
