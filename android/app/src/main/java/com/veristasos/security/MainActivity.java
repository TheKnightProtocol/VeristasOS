package com.veristasos.security;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.JsResult;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import com.veristasos.security.network.VeristasApiClient;

import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {
    private static final int PERMISSION_REQ_CODE = 201;
    private static final String PREF_NAME = "VeristasOS_Prefs";
    private static final String KEY_SERVER_URL = "server_url";
    public static final String DEFAULT_SERVER_URL = "https://low-versions-determine-proposed.trycloudflare.com";

    private WebView webView;
    private ProgressBar progressBar;
    private LinearLayout errorLayout;
    private TextView errorText;
    private SharedPreferences prefs;
    private String currentServerUrl;
    private long backPressedTime = 0;
    private boolean hasSyncedOnce = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // 1. Strictly enforce portrait orientation in code
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);

        // 2. Style status bar to match VeristasOS cyber dark theme (#0F1015)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Window window = getWindow();
            window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
            window.setStatusBarColor(0xFF0F1015);
            window.setNavigationBarColor(0xFF0A0B0E);
        }

        prefs = getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        currentServerUrl = prefs.getString(KEY_SERVER_URL, DEFAULT_SERVER_URL);
        VeristasApiClient.setBaseUrl(currentServerUrl);

        // 3. Build UI programmatically for maximum portability & speed
        FrameLayout rootLayout = new FrameLayout(this);
        rootLayout.setBackgroundColor(0xFF0F1015);

        // WebView
        webView = new WebView(this);
        webView.setBackgroundColor(0xFF0F1015);
        FrameLayout.LayoutParams webParams = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        );
        rootLayout.addView(webView, webParams);

        // Horizontal Top Progress Bar
        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progressBar.setMax(100);
        progressBar.setProgress(0);
        FrameLayout.LayoutParams progParams = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            8
        );
        progParams.gravity = Gravity.TOP;
        rootLayout.addView(progressBar, progParams);

        // Sleek Error / Connection Fallback Overlay
        errorLayout = buildErrorLayout();
        errorLayout.setVisibility(View.GONE);
        FrameLayout.LayoutParams errParams = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        );
        rootLayout.addView(errorLayout, errParams);

        setContentView(rootLayout);

        // 4. Configure WebView with full rich PWA / Web app capabilities
        configureWebView();

        // 5. Load the VeristasOS mobile website smoothly
        loadApp();
    }

    private void configureWebView() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.KITKAT) {
            webView.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        }
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setUseWideViewPort(true);
        ws.setLoadWithOverviewMode(true);
        ws.setSupportZoom(false);
        ws.setBuiltInZoomControls(false);
        ws.setDisplayZoomControls(false);
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.JELLY_BEAN) {
            ws.setAllowFileAccessFromFileURLs(true);
            ws.setAllowUniversalAccessFromFileURLs(true);
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            ws.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        }
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        ws.setUserAgentString(ws.getUserAgentString() + " VeristasOS-Android-App/1.0");

        // JavaScript Bridge: web app can invoke native capabilities
        webView.addJavascriptInterface(new AndroidAppBridge(), "AndroidGuard");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                if (url == null) return false;
                if (url.startsWith("tel:") || url.startsWith("sms:") || url.startsWith("mailto:") || url.startsWith("intent:")) {
                    try {
                        Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                        startActivity(intent);
                        return true;
                    } catch (Exception ignored) {}
                }
                return false;
            }

            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                progressBar.setVisibility(View.VISIBLE);
                errorLayout.setVisibility(View.GONE);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                progressBar.setVisibility(View.GONE);
                try {
                    view.evaluateJavascript("document.documentElement.classList.add('in-android-app'); if(document.body) document.body.classList.add('in-android-app');", null);
                } catch (Exception ignored) {}
                // Only sync once on startup, not continuously on every refresh
                if (!hasSyncedOnce) {
                    hasSyncedOnce = true;
                    syncDeviceSmsInBackground();
                }
            }

            @Override
            public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
                handleLoadError(failingUrl, description);
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                    if (request.isForMainFrame()) {
                        handleLoadError(request.getUrl().toString(), error.getDescription().toString());
                    }
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                progressBar.setProgress(newProgress);
                if (newProgress >= 100) {
                    progressBar.setVisibility(View.GONE);
                }
            }

            @Override
            public boolean onJsAlert(WebView view, String url, String message, final JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                    .setTitle("VeristasOS")
                    .setMessage(message)
                    .setPositiveButton(android.R.string.ok, new DialogInterface.OnClickListener() {
                        @Override
                        public void onClick(DialogInterface dialog, int which) {
                            result.confirm();
                        }
                    })
                    .setCancelable(false)
                    .create()
                    .show();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, final JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                    .setTitle("VeristasOS")
                    .setMessage(message)
                    .setPositiveButton(android.R.string.ok, new DialogInterface.OnClickListener() {
                        @Override
                        public void onClick(DialogInterface dialog, int which) {
                            result.confirm();
                        }
                    })
                    .setNegativeButton(android.R.string.cancel, new DialogInterface.OnClickListener() {
                        @Override
                        public void onClick(DialogInterface dialog, int which) {
                            result.cancel();
                        }
                    })
                    .setCancelable(false)
                    .create()
                    .show();
                return true;
            }
        });
    }

    private void handleLoadError(String failingUrl, String desc) {
        if (failingUrl != null && failingUrl.startsWith("file:///android_asset/")) {
            return;
        }
        progressBar.setVisibility(View.GONE);
        errorLayout.setVisibility(View.VISIBLE);
        if (errorText != null) {
            errorText.setText("Unable to connect to VeristasOS server:\n" + currentServerUrl + "\n(" + desc + ")");
        }
    }

    private void loadApp() {
        if (currentServerUrl != null && !currentServerUrl.isEmpty()) {
            webView.loadUrl(currentServerUrl);
        } else {
            loadOfflineBundle();
        }
    }

    private void loadOfflineBundle() {
        webView.loadUrl("file:///android_asset/index.html");
        errorLayout.setVisibility(View.GONE);
    }

    private LinearLayout buildErrorLayout() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setBackgroundColor(0xFF0F1015);
        layout.setPadding(48, 48, 48, 48);

        TextView icon = new TextView(this);
        icon.setText("🛡️");
        icon.setTextSize(48f);
        icon.setGravity(Gravity.CENTER);
        layout.addView(icon);

        TextView title = new TextView(this);
        title.setText("VeristasOS Connection");
        title.setTextSize(18f);
        title.setTextColor(0xFF00F0FF);
        title.setGravity(Gravity.CENTER);
        title.setPadding(0, 16, 0, 16);
        layout.addView(title);

        errorText = new TextView(this);
        errorText.setText("Connecting to VeristasOS server...");
        errorText.setTextSize(13f);
        errorText.setTextColor(0xFF94A3B8);
        errorText.setGravity(Gravity.CENTER);
        errorText.setPadding(0, 0, 0, 32);
        layout.addView(errorText);

        Button btnRetry = new Button(this);
        btnRetry.setText("🔄 Retry Live Connection");
        btnRetry.setBackgroundColor(0xFF0284C7);
        btnRetry.setTextColor(0xFFFFFFFF);
        btnRetry.setPadding(24, 16, 24, 16);
        btnRetry.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                errorLayout.setVisibility(View.GONE);
                loadApp();
            }
        });
        layout.addView(btnRetry);

        Button btnOffline = new Button(this);
        btnOffline.setText("📦 Use Bundled Offline Mode");
        btnOffline.setBackgroundColor(0xFF1E293B);
        btnOffline.setTextColor(0xFF00F0FF);
        btnOffline.setPadding(24, 16, 24, 16);
        LinearLayout.LayoutParams offParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        );
        offParams.topMargin = 16;
        btnOffline.setLayoutParams(offParams);
        btnOffline.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                loadOfflineBundle();
            }
        });
        layout.addView(btnOffline);

        Button btnChangeUrl = new Button(this);
        btnChangeUrl.setText("⚙️ Change Server URL");
        btnChangeUrl.setBackgroundColor(0xFF161820);
        btnChangeUrl.setTextColor(0xFFE2E8F0);
        btnChangeUrl.setPadding(24, 16, 24, 16);
        LinearLayout.LayoutParams changeParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        );
        changeParams.topMargin = 16;
        btnChangeUrl.setLayoutParams(changeParams);
        btnChangeUrl.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                showServerUrlDialog();
            }
        });
        layout.addView(btnChangeUrl);

        return layout;
    }

    private void showServerUrlDialog() {
        final EditText input = new EditText(this);
        input.setText(currentServerUrl);
        input.setTextColor(0xFFFFFFFF);
        input.setBackgroundColor(0xFF1E293B);
        input.setPadding(24, 20, 24, 20);

        new AlertDialog.Builder(this)
            .setTitle("Set VeristasOS Server URL")
            .setMessage("Enter Cloudflare tunnel URL or local IP (e.g. http://192.168.1.5:8000):")
            .setView(input)
            .setPositiveButton("Connect", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    String newUrl = input.getText().toString().trim();
                    if (!newUrl.isEmpty()) {
                        saveAndLoadServerUrl(newUrl);
                    }
                }
            })
            .setNeutralButton("Reset to Default", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    saveAndLoadServerUrl(DEFAULT_SERVER_URL);
                }
            })
            .setNegativeButton("Cancel", null)
            .show();
    }

    private void saveAndLoadServerUrl(String newUrl) {
        currentServerUrl = newUrl;
        prefs.edit().putString(KEY_SERVER_URL, currentServerUrl).apply();
        VeristasApiClient.setBaseUrl(currentServerUrl);
        Toast.makeText(this, "Connecting to: " + currentServerUrl, Toast.LENGTH_SHORT).show();
        errorLayout.setVisibility(View.GONE);
        loadApp();
    }

    private void requestSmsAndNotificationPermissions() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            List<String> perms = new ArrayList<String>();
            if (checkSelfPermission(Manifest.permission.RECEIVE_SMS) != PackageManager.PERMISSION_GRANTED) {
                perms.add(Manifest.permission.RECEIVE_SMS);
            }
            if (checkSelfPermission(Manifest.permission.READ_SMS) != PackageManager.PERMISSION_GRANTED) {
                perms.add(Manifest.permission.READ_SMS);
            }
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                perms.add(Manifest.permission.POST_NOTIFICATIONS);
            }
            if (!perms.isEmpty()) {
                requestPermissions(perms.toArray(new String[0]), PERMISSION_REQ_CODE);
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            if (backPressedTime + 2000 > System.currentTimeMillis()) {
                super.onBackPressed();
            } else {
                Toast.makeText(this, "Press back again to exit VeristasOS", Toast.LENGTH_SHORT).show();
                backPressedTime = System.currentTimeMillis();
            }
        }
    }

    public class AndroidAppBridge {
        @JavascriptInterface
        public void openAccessibilitySettings() {
            Intent intent = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
            startActivity(intent);
        }

        @JavascriptInterface
        public void requestSmsPermissions() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    requestSmsAndNotificationPermissions();
                }
            });
        }

        @JavascriptInterface
        public void openAppSettings() {
            try {
                Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                intent.setData(Uri.fromParts("package", getPackageName(), null));
                startActivity(intent);
            } catch (Exception e) {
                Intent intent = new Intent(Settings.ACTION_SETTINGS);
                startActivity(intent);
            }
        }

        @JavascriptInterface
        public void showToast(String message) {
            Toast.makeText(MainActivity.this, message, Toast.LENGTH_SHORT).show();
        }

        @JavascriptInterface
        public String getServerUrl() {
            return currentServerUrl;
        }

        @JavascriptInterface
        public void setServerUrl(String newUrl) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    saveAndLoadServerUrl(newUrl);
                }
            });
        }

        @JavascriptInterface
        public String readDeviceSms() {
            return readSmsFromPhone(100);
        }

        @JavascriptInterface
        public void triggerSmsSync() {
            syncDeviceSmsInBackground();
        }

        @JavascriptInterface
        public String getDeviceId() {
            try {
                return Settings.Secure.getString(getContentResolver(), Settings.Secure.ANDROID_ID);
            } catch (Exception e) {
                return "device_" + Build.MODEL.replaceAll("[^a-zA-Z0-9]", "_");
            }
        }

        @JavascriptInterface
        public boolean hasSmsPermission() {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                return checkSelfPermission(Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED;
            }
            return true;
        }

        @JavascriptInterface
        public boolean isDefaultBrowser() {
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    android.app.role.RoleManager roleManager = (android.app.role.RoleManager) getSystemService(Context.ROLE_SERVICE);
                    if (roleManager != null && roleManager.isRoleAvailable(android.app.role.RoleManager.ROLE_BROWSER)) {
                        return roleManager.isRoleHeld(android.app.role.RoleManager.ROLE_BROWSER);
                    }
                }
                Intent testIntent = new Intent(Intent.ACTION_VIEW, Uri.parse("https://google.com"));
                ResolveInfo defaultResolve = getPackageManager().resolveActivity(testIntent, PackageManager.MATCH_DEFAULT_ONLY);
                if (defaultResolve != null && defaultResolve.activityInfo != null) {
                    return getPackageName().equals(defaultResolve.activityInfo.packageName);
                }
            } catch (Exception ignored) {}
            return false;
        }

        @JavascriptInterface
        public void syncNow() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Toast.makeText(MainActivity.this, "Scanning device SMS inbox...", Toast.LENGTH_SHORT).show();
                    syncDeviceSmsInBackground();
                }
            });
        }

        @JavascriptInterface
        public void openDefaultBrowserSettings() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                            android.app.role.RoleManager roleManager = (android.app.role.RoleManager) getSystemService(Context.ROLE_SERVICE);
                            if (roleManager != null && roleManager.isRoleAvailable(android.app.role.RoleManager.ROLE_BROWSER)) {
                                Intent intent = roleManager.createRequestRoleIntent(android.app.role.RoleManager.ROLE_BROWSER);
                                startActivity(intent);
                                return;
                            }
                        }
                        Intent intent = new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS);
                        startActivity(intent);
                    } catch (Exception e) {
                        try {
                            Intent intent = new Intent(Settings.ACTION_SETTINGS);
                            startActivity(intent);
                        } catch (Exception ignored) {}
                    }
                }
            });
        }

        @JavascriptInterface
        public void testLinkShield(final String testUrl) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        Intent intent = new Intent(MainActivity.this, LinkInterceptionActivity.class);
                        intent.setData(Uri.parse(testUrl));
                        intent.putExtra("source_app", "VeristasOS In-App Shield");
                        startActivity(intent);
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "Test failed: " + e.getMessage(), Toast.LENGTH_SHORT).show();
                    }
                }
            });
        }
    }

    /**
     * Reads real SMS from phone inbox using ContentResolver safely.
     * Returns a JSON array string of {sender, body, timestamp, app} objects.
     */
    private String readSmsFromPhone(int limit) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M &&
                checkSelfPermission(Manifest.permission.READ_SMS) != PackageManager.PERMISSION_GRANTED) {
                return "[]";
            }

            org.json.JSONArray smsArray = new org.json.JSONArray();
            java.text.SimpleDateFormat sdf = new java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", java.util.Locale.US);

            Cursor cursor = getContentResolver().query(
                android.net.Uri.parse("content://sms/inbox"),
                null,
                null, null, "date DESC"
            );

            if (cursor != null) {
                int addrIdx = cursor.getColumnIndex("address");
                int bodyIdx = cursor.getColumnIndex("body");
                int dateIdx = cursor.getColumnIndex("date");

                int count = 0;
                while (cursor.moveToNext() && count < limit) {
                    String sender = (addrIdx != -1) ? cursor.getString(addrIdx) : "Unknown";
                    String body = (bodyIdx != -1) ? cursor.getString(bodyIdx) : "";
                    long dateMs = (dateIdx != -1) ? cursor.getLong(dateIdx) : System.currentTimeMillis();

                    if (sender == null) sender = "Unknown";
                    if (body == null || body.trim().isEmpty()) continue;

                    org.json.JSONObject smsObj = new org.json.JSONObject();
                    smsObj.put("sender", sender);
                    smsObj.put("body", body);
                    smsObj.put("app", "SMS");
                    smsObj.put("timestamp", sdf.format(new java.util.Date(dateMs)));
                    smsArray.put(smsObj);
                    count++;
                }
                cursor.close();
            }
            return smsArray.toString();
        } catch (Exception e) {
            return "[]";
        }
    }

    /**
     * Background thread: reads real SMS from phone and POSTs them to
     * the VeristasOS backend for analysis. Called on every page load.
     */
    private void syncDeviceSmsInBackground() {
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    String smsJson = readSmsFromPhone(100);
                    org.json.JSONArray smsArray = new org.json.JSONArray(smsJson);
                    if (smsArray.length() == 0) return;

                    String deviceId = "default_device";
                    try {
                        deviceId = Settings.Secure.getString(getContentResolver(), Settings.Secure.ANDROID_ID);
                    } catch (Exception ignored) {}

                    org.json.JSONObject payload = new org.json.JSONObject();
                    payload.put("messages", smsArray);
                    payload.put("user_name", "Android Mobile User");
                    payload.put("device_id", deviceId);

                    java.net.URL url = new java.net.URL(currentServerUrl + "/api/device/sync_messages");
                    java.net.HttpURLConnection conn = (java.net.HttpURLConnection) url.openConnection();
                    conn.setRequestMethod("POST");
                    conn.setRequestProperty("Content-Type", "application/json; utf-8");
                    conn.setConnectTimeout(10000);
                    conn.setReadTimeout(10000);
                    conn.setDoOutput(true);

                    byte[] input = payload.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
                    java.io.OutputStream os = conn.getOutputStream();
                    os.write(input, 0, input.length);
                    os.flush();
                    os.close();

                    int responseCode = conn.getResponseCode();
                    conn.disconnect();

                    if (responseCode >= 200 && responseCode < 300) {
                        runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                // Refresh both dashboard and device messages after sync
                                if (webView != null) {
                                    webView.evaluateJavascript(
                                        "if(typeof loadDashboardSummary==='function') loadDashboardSummary(); " +
                                        "if(typeof loadDeviceMessages==='function') loadDeviceMessages();",
                                        null
                                    );
                                }
                            }
                        });
                    }
                } catch (Exception e) {
                    // Silent fail — network might not be ready yet
                }
            }
        }).start();
    }
}
