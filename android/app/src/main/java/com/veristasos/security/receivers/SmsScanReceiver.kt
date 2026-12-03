package com.veristasos.security.receivers

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import android.provider.Telephony
import android.util.Log
import android.widget.Toast
import androidx.core.app.NotificationCompat
import com.veristasos.security.network.VeristasApiClient
import org.json.JSONObject

class SmsScanReceiver : BroadcastReceiver() {

    companion object {
        private const val TAG = "SmsScanReceiver"
        private const val CHANNEL_ID = "veristas_threat_alerts"
    }

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Telephony.Sms.Intents.SMS_RECEIVED_ACTION) return

        val messages = Telephony.Sms.Intents.getMessagesFromIntent(intent)
        for (sms in messages) {
            val sender = sms.displayOriginatingAddress ?: "Unknown"
            val body = sms.displayMessageBody ?: ""

            Log.d(TAG, "Incoming SMS from $sender: $body")

            // Send to VeristasOS backend for real-time Trust Firewall evaluation
            VeristasApiClient.syncSingleMessage(sender, body, "SMS", object : VeristasApiClient.Callback {
                override fun onSuccess(response: JSONObject) {
                    val msgList = response.optJSONArray("messages")
                    if (msgList != null && msgList.length() > 0) {
                        val first = msgList.getJSONObject(0)
                        val status = first.optString("security_status", "SECURE").uppercase()
                        val category = first.optString("threat_category", "")

                        if (status == "INSECURE") {
                            showThreatNotification(context, sender, category, body)
                        }
                    }
                }

                override fun onError(error: String) {
                    Log.w(TAG, "Failed to analyze SMS: $error")
                }
            })
        }
    }

    private fun showThreatNotification(context: Context, sender: String, category: String, body: String) {
        val notificationManager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "VeristasOS Scam Threat Alerts",
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "High-priority alerts for detected mobile scams and phishing SMS"
            }
            notificationManager.createNotificationChannel(channel)
        }

        val builder = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.stat_notify_error)
            .setContentTitle("🚨 SCAM ALERT: $category")
            .setContentText("From $sender: $body")
            .setStyle(NotificationCompat.BigTextStyle().bigText("Suspicious message detected from $sender.\n\n$body\n\nDo not click links or call numbers."))
            .setPriority(NotificationCompat.PRIORITY_MAX)
            .setAutoCancel(true)

        notificationManager.notify((System.currentTimeMillis() % 10000).toInt(), builder.build())
        Toast.makeText(context, "🚨 VERISTASOS: Insecure SMS detected from $sender!", Toast.LENGTH_LONG).show()
    }
}
