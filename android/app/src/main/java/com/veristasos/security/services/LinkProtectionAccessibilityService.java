package com.veristasos.security.services;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.Toast;
import com.veristasos.security.LinkInterceptionActivity;
import com.veristasos.security.network.VeristasApiClient;
import org.json.JSONObject;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class LinkProtectionAccessibilityService extends AccessibilityService {
    private static final String TAG = "LinkProtectionService";
    private static final Pattern URL_PATTERN = Pattern.compile(
        "(https?://|www\\.)[a-zA-Z0-9\\-\\._~:/?#\\[\\]@!$&'()*+,;=]+",
        Pattern.CASE_INSENSITIVE
    );

    private final LinkedHashSet<String> recentUrls = new LinkedHashSet<>();
    private long lastScanTime = 0;
    private String lastInterceptedUrl = "";
    private long lastInterceptTime = 0;

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null) return;

        CharSequence pkgSeq = event.getPackageName();
        String packageName = (pkgSeq != null) ? pkgSeq.toString() : "";

        // NEVER inspect our own app — prevents UI freeze and infinite loops
        if (packageName.equalsIgnoreCase(getPackageName()) || packageName.contains("veristasos")) {
            return;
        }

        String sourceApp = "External App";
        String pLower = packageName.toLowerCase();
        if (pLower.contains("whatsapp")) sourceApp = "WhatsApp";
        else if (pLower.contains("telegram")) sourceApp = "Telegram";
        else if (pLower.contains("chrome")) sourceApp = "Chrome";
        else if (pLower.contains("messaging") || pLower.contains("sms") || pLower.contains("mms")) sourceApp = "SMS";
        else if (pLower.contains("gmail") || pLower.contains("email") || pLower.contains("mail")) sourceApp = "Gmail";
        else if (pLower.contains("twitter") || pLower.contains("com.x")) sourceApp = "X (Twitter)";
        else if (pLower.contains("facebook") || pLower.contains("katana")) sourceApp = "Facebook";
        else if (pLower.contains("instagram")) sourceApp = "Instagram";
        else if (pLower.contains("browser")) sourceApp = "Browser";

        int eventType = event.getEventType();

        // ══════════════════════════════════════════════════════════════
        // 1. ACTIVE USER CLICK ON A LINK
        // ══════════════════════════════════════════════════════════════
        if (eventType == AccessibilityEvent.TYPE_VIEW_CLICKED) {
            String clickedUrl = extractUrlFromEvent(event);
            if (clickedUrl != null && !clickedUrl.isEmpty()) {
                Log.d(TAG, "User CLICKED link in " + sourceApp + ": " + clickedUrl);
                launchInterceptor(clickedUrl, sourceApp);
                return;
            }
        }

        // ══════════════════════════════════════════════════════════════
        // 2. PASSIVE BACKGROUND SCANNING (Throttled for performance)
        // ══════════════════════════════════════════════════════════════
        if (eventType == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED) {
            long now = System.currentTimeMillis();
            if (now - lastScanTime < 1500) {
                return;
            }
            lastScanTime = now;
        }

        AccessibilityNodeInfo sourceNode = event.getSource();
        if (sourceNode != null) {
            findAndInspectUrls(sourceNode, sourceApp, 0);
        }
    }

    private synchronized void launchInterceptor(String url, String sourceApp) {
        long now = System.currentTimeMillis();
        // Prevent duplicate popup if user taps rapidly on same link within 2.5 seconds
        if (url.equalsIgnoreCase(lastInterceptedUrl) && (now - lastInterceptTime < 2500)) {
            return;
        }
        lastInterceptedUrl = url;
        lastInterceptTime = now;

        try {
            Intent interceptIntent = new Intent(this, LinkInterceptionActivity.class);
            interceptIntent.setData(Uri.parse(url));
            interceptIntent.putExtra("url", url);
            interceptIntent.putExtra("source_app", sourceApp);
            interceptIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            startActivity(interceptIntent);
        } catch (Exception e) {
            Log.e(TAG, "Failed to launch LinkInterceptionActivity: " + e.getMessage());
        }
    }

    private String extractUrlFromEvent(AccessibilityEvent event) {
        try {
            // Check direct text from event
            List<CharSequence> texts = event.getText();
            if (texts != null) {
                for (CharSequence t : texts) {
                    if (t != null) {
                        String url = findFirstUrl(t.toString());
                        if (url != null) return url;
                    }
                }
            }

            // Check source node and immediate children/parent
            AccessibilityNodeInfo node = event.getSource();
            if (node != null) {
                String url = extractUrlFromNodeDeep(node, 0);
                if (url != null) return url;
            }
        } catch (Exception e) {
            Log.e(TAG, "Error extracting clicked URL: " + e.getMessage());
        }
        return null;
    }

    private String extractUrlFromNodeDeep(AccessibilityNodeInfo node, int depth) {
        if (node == null || depth > 3) return null;
        try {
            CharSequence text = node.getText();
            CharSequence desc = node.getContentDescription();
            String combined = (text != null ? text.toString() : "") + " " + (desc != null ? desc.toString() : "");
            String url = findFirstUrl(combined);
            if (url != null) return url;

            // Check parent if user tapped a child element inside link
            if (depth == 0) {
                AccessibilityNodeInfo parent = node.getParent();
                if (parent != null) {
                    CharSequence pText = parent.getText();
                    CharSequence pDesc = parent.getContentDescription();
                    String pCombined = (pText != null ? pText.toString() : "") + " " + (pDesc != null ? pDesc.toString() : "");
                    String pUrl = findFirstUrl(pCombined);
                    if (pUrl != null) return pUrl;
                }
            }

            int count = Math.min(node.getChildCount(), 10);
            for (int i = 0; i < count; i++) {
                AccessibilityNodeInfo child = node.getChild(i);
                if (child != null) {
                    String childUrl = extractUrlFromNodeDeep(child, depth + 1);
                    if (childUrl != null) return childUrl;
                }
            }
        } catch (Exception ignored) {}
        return null;
    }

    private String findFirstUrl(String text) {
        if (text == null || text.trim().isEmpty()) return null;
        Matcher m = URL_PATTERN.matcher(text);
        if (m.find()) {
            String extracted = cleanUrl(m.group());
            if (extracted.length() >= 8 && !extracted.endsWith("...")) {
                return extracted;
            }
        }
        return null;
    }

    private String cleanUrl(String raw) {
        if (raw == null) return "";
        String url = raw.trim();
        while (url.endsWith(".") || url.endsWith(",") || url.endsWith(")") ||
               url.endsWith("]") || url.endsWith(">") || url.endsWith(";") ||
               url.endsWith("\"") || url.endsWith("'")) {
            url = url.substring(0, url.length() - 1);
        }
        return url;
    }

    private void findAndInspectUrls(AccessibilityNodeInfo node, String sourceApp, int depth) {
        if (node == null || depth > 4) return;

        CharSequence textSeq = node.getText();
        CharSequence descSeq = node.getContentDescription();
        String combined = (textSeq != null ? textSeq.toString() : "") + " " + (descSeq != null ? descSeq.toString() : "");

        Matcher matcher = URL_PATTERN.matcher(combined);
        while (matcher.find()) {
            String extractedUrl = cleanUrl(matcher.group());
            if (extractedUrl.length() < 10 || extractedUrl.endsWith("...")) continue;
            if (!recentUrls.contains(extractedUrl)) {
                recentUrls.add(extractedUrl);
                if (recentUrls.size() > 50) {
                    recentUrls.remove(recentUrls.iterator().next());
                }
                inspectUrlWithVeristas(extractedUrl, sourceApp);
            }
        }

        int childCount = Math.min(node.getChildCount(), 20);
        for (int i = 0; i < childCount; i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null) {
                findAndInspectUrls(child, sourceApp, depth + 1);
            }
        }
    }

    private void inspectUrlWithVeristas(String url, final String sourceApp) {
        Log.d(TAG, "Background passive link scan in " + sourceApp + ": " + url);

        VeristasApiClient.checkLink(url, sourceApp, new VeristasApiClient.Callback() {
            @Override
            public void onSuccess(JSONObject response) {
                JSONObject result = response.optJSONObject("result");
                if (result == null) return;
                String riskLevel = result.optString("risk_level", "GREEN").toUpperCase();
                String verdict = result.optString("verdict", "");

                if ("RED".equals(riskLevel)) {
                    showWarningToast("🚨 VERISTASOS BLOCKED: Phishing / Scam link detected in " + sourceApp + "! (" + verdict + ")");
                    launchInterceptor(url, sourceApp);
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
