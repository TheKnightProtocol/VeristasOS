package com.veristasos.security.network;

import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class VeristasApiClient {
    private static final String TAG = "VeristasApiClient";
    public static String baseUrl = "https://low-versions-determine-proposed.trycloudflare.com";
    private static final ExecutorService executor = Executors.newSingleThreadExecutor();
    private static final Handler mainHandler = new Handler(Looper.getMainLooper());

    public static void setBaseUrl(String url) {
        if (url != null && !url.trim().isEmpty()) {
            baseUrl = url.trim();
            if (baseUrl.endsWith("/")) {
                baseUrl = baseUrl.substring(0, baseUrl.length() - 1);
            }
        }
    }

    public interface Callback {
        void onSuccess(JSONObject response);
        void onError(String error);
    }

    private static void postJson(final String endpoint, final JSONObject payload, final Callback callback) {
        executor.execute(new Runnable() {
            @Override
            public void run() {
                HttpURLConnection conn = null;
                try {
                    URL url = new URL(baseUrl + endpoint);
                    conn = (HttpURLConnection) url.openConnection();
                    conn.setRequestMethod("POST");
                    conn.setRequestProperty("Content-Type", "application/json; utf-8");
                    conn.setRequestProperty("Accept", "application/json");
                    conn.setConnectTimeout(5000);
                    conn.setReadTimeout(5000);
                    conn.setDoOutput(true);

                    byte[] input = payload.toString().getBytes(StandardCharsets.UTF_8);
                    OutputStream os = conn.getOutputStream();
                    os.write(input, 0, input.length);
                    os.flush();
                    os.close();

                    int responseCode = conn.getResponseCode();
                    InputStream is = (responseCode >= 200 && responseCode < 300) ? conn.getInputStream() : conn.getErrorStream();
                    BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null) {
                        sb.append(line);
                    }
                    br.close();

                    final JSONObject jsonResponse = new JSONObject(sb.toString());
                    mainHandler.post(new Runnable() {
                        @Override
                        public void run() {
                            if (callback != null) callback.onSuccess(jsonResponse);
                        }
                    });
                } catch (final Exception e) {
                    Log.e(TAG, "Request to " + endpoint + " failed: " + e.getMessage());
                    mainHandler.post(new Runnable() {
                        @Override
                        public void run() {
                            if (callback != null) callback.onError(e.getMessage());
                        }
                    });
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }
        });
    }

    public static void checkLink(String url, String sourceApp, Callback callback) {
        try {
            JSONObject payload = new JSONObject();
            payload.put("url", url);
            payload.put("source_app", sourceApp);
            payload.put("user_name", "Android Mobile User");
            postJson("/api/device/check_link", payload, callback);
        } catch (Exception e) {
            if (callback != null) callback.onError(e.getMessage());
        }
    }

    public static void syncSingleMessage(String sender, String body, String app, Callback callback) {
        try {
            JSONObject msgItem = new JSONObject();
            msgItem.put("sender", sender);
            msgItem.put("body", body);
            msgItem.put("app", app);

            JSONArray array = new JSONArray();
            array.put(msgItem);

            JSONObject payload = new JSONObject();
            payload.put("messages", array);
            payload.put("user_name", "Android Mobile User");

            postJson("/api/device/sync_messages", payload, callback);
        } catch (Exception e) {
            if (callback != null) callback.onError(e.getMessage());
        }
    }

    public static void inspectDownload(String fileName, String sourceUrl, String sourceType, List<String> permissions, Callback callback) {
        try {
            JSONArray permsArray = new JSONArray();
            if (permissions != null) {
                for (String p : permissions) {
                    permsArray.put(p);
                }
            }

            JSONObject payload = new JSONObject();
            payload.put("file_name", fileName);
            payload.put("source_url", sourceUrl);
            payload.put("source_type", sourceType);
            payload.put("permissions_requested", permsArray);

            postJson("/api/device/inspect_download", payload, callback);
        } catch (Exception e) {
            if (callback != null) callback.onError(e.getMessage());
        }
    }

    public static void checkEmail(String sender, String subject, String preview, Callback callback) {
        try {
            JSONObject payload = new JSONObject();
            payload.put("sender", sender);
            payload.put("subject", subject);
            payload.put("preview", preview);
            payload.put("source", "Gmail Notification");
            payload.put("user_name", "Android Mobile User");
            postJson("/api/device/check_email", payload, callback);
        } catch (Exception e) {
            if (callback != null) callback.onError(e.getMessage());
        }
    }
}
