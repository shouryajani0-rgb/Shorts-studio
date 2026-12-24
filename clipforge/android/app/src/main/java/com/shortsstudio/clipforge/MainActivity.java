package com.shortsstudio.clipforge;

import android.app.Activity;
import android.os.Bundle;
import android.os.Build;
import android.graphics.Color;
import android.content.Intent;
import android.net.Uri;
import android.webkit.*;
import android.widget.*;
import android.view.ViewGroup;

public class MainActivity extends Activity {
    private WebView web;
    private ValueCallback<Uri[]> uploadCallback;
    private static final int PICK_FILE = 42;
    private String serverHost = "";
    private static final String DEFAULT_SERVER = "https://clipforge-private-puit.onrender.com";
    private int serverPort = 443;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        String saved = getPreferences(0).getString("server", DEFAULT_SERVER);
        if (saved.isEmpty()) saved = DEFAULT_SERVER;
        getPreferences(0).edit().putString("server", saved).apply();
        open(saved);
    }

    private boolean validServer(String value) {
        try {
            Uri uri = Uri.parse(value);
            return "https".equalsIgnoreCase(uri.getScheme())
                && uri.getHost() != null && !uri.getHost().isEmpty()
                && uri.getUserInfo() == null;
        } catch (Exception e) { return false; }
    }

    private void showSetup() {
        web = null;
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(36, 60, 36, 36);
        box.setBackgroundColor(Color.rgb(12,16,25));

        TextView title = new TextView(this);
        title.setText("ClipForge");
        title.setTextSize(30);
        title.setTextColor(Color.WHITE);
        box.addView(title);

        TextView info = new TextView(this);
        info.setText("Connect to your deployed ClipForge server. The video processing runs on that server, not on your phone. Paste its HTTPS address below.");
        info.setTextColor(Color.LTGRAY);
        info.setPadding(0,20,0,20);
        box.addView(info);

        EditText url = new EditText(this);
        url.setSingleLine(true);
        url.setInputType( android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_URI );
        url.setHint("https://your-clipforge-server.example");
        url.setTextColor(Color.WHITE);
        url.setHintTextColor(Color.GRAY);
        String saved = getPreferences(0).getString("server", "");
        url.setText(saved);
        box.addView(url);

        Button go = new Button(this);
        go.setText("Connect");
        box.addView(go);
        setContentView(box);

        go.setOnClickListener(v -> {
            String value = url.getText().toString().trim();
            if (!validServer(value)) {
                url.setError("Enter a valid HTTPS server address");
                return;
            }
            while (value.endsWith("/")) value = value.substring(0, value.length()-1);
            getPreferences(0).edit().putString("server", value).apply();
            open(value);
        });
    }

    private void open(String address) {
        if (!validServer(address)) { showSetup(); return; }
        serverHost = Uri.parse(address).getHost();
        serverPort = Uri.parse(address).getPort() == -1 ? 443 : Uri.parse(address).getPort();

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(12,16,25));

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setPadding(14, 4, 14, 4);
        bar.setBackgroundColor(Color.rgb(18,25,23));

        TextView label = new TextView(this);
        label.setText("CLIPFORGE");
        label.setTextColor(Color.WHITE);
        label.setTextSize(13);
        label.setGravity(android.view.Gravity.CENTER_VERTICAL);
        bar.addView(label, new LinearLayout.LayoutParams(0, 48, 1));

        Button change = new Button(this);
        change.setText("Change server");
        change.setTextSize(11);
        bar.addView(change);
        change.setOnClickListener(v -> showSetup());

        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(12,16,25));
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= 26) settings.setSafeBrowsingEnabled(true);

        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                boolean trusted = "https".equalsIgnoreCase(uri.getScheme())
                    && serverHost.equalsIgnoreCase(uri.getHost())
                    && (uri.getPort() == -1 ? 443 : uri.getPort()) == serverPort;
                if (!trusted) Toast.makeText(MainActivity.this, "Only your configured HTTPS server is allowed inside ClipForge.", Toast.LENGTH_LONG).show();
                return !trusted;
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) Toast.makeText(MainActivity.this, "Could not reach ClipForge. Check your server address and connection.", Toast.LENGTH_LONG).show();
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (uploadCallback != null) uploadCallback.onReceiveValue(null);
                uploadCallback = callback;
                try {
                    startActivityForResult(params.createIntent(), PICK_FILE);
                    return true;
                } catch (Exception e) {
                    uploadCallback = null;
                    callback.onReceiveValue(null);
                    Toast.makeText(MainActivity.this, "Unable to open the file picker.", Toast.LENGTH_SHORT).show();
                    return false;
                }
            }
        });

        root.addView(bar, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(web, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        setContentView(root);
        web.loadUrl(address);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == PICK_FILE && uploadCallback != null) {
            uploadCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
            uploadCallback = null;
        }
    }

    @Override public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override protected void onDestroy() {
        if (uploadCallback != null) { uploadCallback.onReceiveValue(null); uploadCallback = null; }
        if (web != null) { web.stopLoading(); web.destroy(); web = null; }
        super.onDestroy();
    }
}
