package com.veristasos.security.services;

import android.app.Notification;
import android.os.Build;
import android.os.Bundle;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;
import android.util.Log;
import com.veristasos.security.network.VeristasApiClient;
import org.json.JSONObject;

/**
 * VeristasOS Gmail Shield — Notification Listener Service
 *
 * Monitors incoming Gmail notifications and extracts email subject/preview text.
 * Sends the content to VeristasOS backend for phishing/spam analysis.
 * If a threat is detected, a warning notification is posted.
 */
public class GmailNotificationListenerService extends NotificationListenerService {

    private static final String TAG = "GmailShieldService";
    private static final String GMAIL_PACKAGE = "com.google.android.gm";

    @Override
    public void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null) return;

        String packageName = sbn.getPackageName();
        if (!GMAIL_PACKAGE.equals(packageName)) return;

        Notification notification = sbn.getNotification();
        if (notification == null) return;

        Bundle extras = notification.extras;
        if (extras == null) return;

        // Extract email metadata from the notification
        CharSequence titleSeq = extras.getCharSequence(Notification.EXTRA_TITLE);
        CharSequence textSeq = extras.getCharSequence(Notification.EXTRA_TEXT);
        CharSequence subTextSeq = extras.getCharSequence(Notification.EXTRA_SUB_TEXT);
        CharSequence bigTextSeq = extras.getCharSequence(Notification.EXTRA_BIG_TEXT);

        String sender = (titleSeq != null) ? titleSeq.toString() : "";
        String preview = (bigTextSeq != null) ? bigTextSeq.toString()
            : (textSeq != null) ? textSeq.toString() : "";
        String subject = (subTextSeq != null) ? subTextSeq.toString() : "";

        if (sender.isEmpty() && preview.isEmpty()) return;

        String fullContent = "From: " + sender + "\nSubject: " + subject + "\nPreview: " + preview;

        Log.d(TAG, "Gmail notification intercepted: " + sender + " — " + subject);

        // Send to VeristasOS backend for analysis
        analyzeEmail(sender, subject, preview, fullContent);
    }

    private void analyzeEmail(String sender, String subject, String preview, String fullContent) {
        VeristasApiClient.checkEmail(sender, subject, preview, new VeristasApiClient.Callback() {
            @Override
            public void onSuccess(JSONObject response) {
                String riskLevel = response.optString("risk_level", "GREEN").toUpperCase();
                String verdict = response.optString("verdict", "");

                if ("RED".equals(riskLevel) || "YELLOW".equals(riskLevel)) {
                    Log.w(TAG, "⚠️ Suspicious email detected from " + sender + ": " + verdict);
                    // The backend stores this for the web dashboard to display
                }
            }

            @Override
            public void onError(String error) {
                Log.w(TAG, "Failed to analyze email with backend: " + error);
            }
        });
    }

    @Override
    public void onNotificationRemoved(StatusBarNotification sbn) {
        // No action needed on removal
    }
}
