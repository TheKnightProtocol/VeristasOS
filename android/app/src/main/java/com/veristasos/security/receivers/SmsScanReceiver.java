package com.veristasos.security.receivers;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.provider.Telephony;
import android.telephony.SmsMessage;
import android.util.Log;
import android.widget.Toast;
import com.veristasos.security.network.VeristasApiClient;
import org.json.JSONArray;
import org.json.JSONObject;

public class SmsScanReceiver extends BroadcastReceiver {
    private static final String TAG = "SmsScanReceiver";
    private static final String CHANNEL_ID = "veristas_threat_alerts";

    @Override
    public void onReceive(final Context context, Intent intent) {
        if (!Telephony.Sms.Intents.SMS_RECEIVED_ACTION.equals(intent.getAction())) return;

        SmsMessage[] messages = Telephony.Sms.Intents.getMessagesFromIntent(intent);
        if (messages == null) return;

        for (SmsMessage sms : messages) {
            final String sender = sms.getDisplayOriginatingAddress() != null ? sms.getDisplayOriginatingAddress() : "Unknown";
            final String body = sms.getDisplayMessageBody() != null ? sms.getDisplayMessageBody() : "";

            Log.d(TAG, "Incoming SMS from " + sender + ": " + body);

            VeristasApiClient.syncSingleMessage(sender, body, "SMS", new VeristasApiClient.Callback() {
                @Override
                public void onSuccess(JSONObject response) {
                    JSONArray msgList = response.optJSONArray("messages");
                    if (msgList != null && msgList.length() > 0) {
                        try {
                            JSONObject first = msgList.getJSONObject(0);
                            String status = first.optString("security_status", "SECURE").toUpperCase();
                            String category = first.optString("threat_category", "");

                            if ("INSECURE".equals(status)) {
                                showThreatNotification(context, sender, category, body);
                            }
                        } catch (Exception e) {
                            Log.e(TAG, "JSON parse error: " + e.getMessage());
                        }
                    }
                }

                @Override
                public void onError(String error) {
                    Log.w(TAG, "Failed to analyze SMS: " + error);
                }
            });
        }
    }

    private void showThreatNotification(Context context, String sender, String category, String body) {
        NotificationManager notificationManager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (notificationManager == null) return;

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                "VeristasOS Scam Threat Alerts",
                NotificationManager.IMPORTANCE_HIGH
            );
            channel.setDescription("High-priority alerts for detected mobile scams and phishing SMS");
            notificationManager.createNotificationChannel(channel);
        }

        Toast.makeText(context, "🚨 VERISTASOS: Insecure SMS detected from " + sender + "! (" + category + ")", Toast.LENGTH_LONG).show();
    }
}
