package com.veristasos.security.services;

import android.accessibilityservice.AccessibilityService;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.Toast;
import com.veristasos.security.network.VeristasApiClient;
import org.json.JSONObject;

import java.util.LinkedHashSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class LinkProtectionAccessibilityService extends AccessibilityService {
    private static final String TAG = "LinkProtectionService";
    private static final Pattern URL_PATTERN = Pattern.compile(
        "(https?://|www\\.)[a-zA-Z0-9\\-\\._~:/?#\\[\\]@!$&'()*+,;=]+",
        Pattern.CASE_INSENSITIVE
    );

    private final LinkedHashSet<String> recentUrls = new LinkedHashSet<>();

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null) return;

        CharSequence pkgSeq = event.getPackageName();
        String packageName = (pkgSeq != null) ? pkgSeq.toString() : "";

        String sourceApp = "Browser";
        if (packageName.toLowerCase().contains("whatsapp")) sourceApp = "WhatsApp";
        else if (packageName.toLowerCase().contains("telegram")) sourceApp = "Telegram";
        else if (packageName.toLowerCase().contains("chrome")) sourceApp = "Chrome";
        else if (packageName.toLowerCase().contains("messaging")) sourceApp = "SMS";

        AccessibilityNodeInfo sourceNode = event.getSource();
        if (sourceNode != null) {
            findAndInspectUrls(sourceNode, sourceApp);
        }
    }

    private void findAndInspectUrls(AccessibilityNodeInfo node, String sourceApp) {
        CharSequence textSeq = node.getText();
        CharSequence descSeq = node.getContentDescription();
        String combined = (textSeq != null ? textSeq.toString() : "") + " " + (descSeq != null ? descSeq.toString() : "");

        Matcher matcher = URL_PATTERN.matcher(combined);
        while (matcher.find()) {
            String extractedUrl = matcher.group();
            if (!recentUrls.contains(extractedUrl)) {
                recentUrls.add(extractedUrl);
                if (recentUrls.size() > 50) {
                    recentUrls.remove(recentUrls.iterator().next());
                }
                inspectUrlWithVeristas(extractedUrl, sourceApp);
            }
        }

        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null) {
                findAndInspectUrls(child, sourceApp);
            }
        }
    }

    private void inspectUrlWithVeristas(String url, final String sourceApp) {
        Log.d(TAG, "Intercepted link in " + sourceApp + ": " + url);

        VeristasApiClient.checkLink(url, sourceApp, new VeristasApiClient.Callback() {
            @Override
            public void onSuccess(JSONObject response) {
                JSONObject result = response.optJSONObject("result");
                if (result == null) return;
                String riskLevel = result.optString("risk_level", "GREEN").toUpperCase();
                String verdict = result.optString("verdict", "");

                if ("RED".equals(riskLevel)) {
                    showWarningToast("🚨 VERISTASOS BLOCKED: Phishing / Scam link detected in " + sourceApp + "! (" + verdict + ")");
                } else if ("YELLOW".equals(riskLevel)) {
                    showWarningToast("⚠️ VERISTASOS CAUTION: Unverified destination link in " + sourceApp + " (" + verdict + ")");
                }
            }

            @Override
            public void onError(String error) {
                Log.w(TAG, "Failed to audit link with backend: " + error);
            }
        });
    }

    private void showWarningToast(final String message) {
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(getApplicationContext(), message, Toast.LENGTH_LONG).show();
            }
        });
    }

    @Override
    public void onInterrupt() {
        Log.w(TAG, "LinkProtectionAccessibilityService interrupted");
    }
}
