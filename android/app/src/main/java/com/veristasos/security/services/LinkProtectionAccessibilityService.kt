package com.veristasos.security.services

import android.accessibilityservice.AccessibilityService
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.Toast
import com.veristasos.security.network.VeristasApiClient
import org.json.JSONObject
import java.util.regex.Pattern

class LinkProtectionAccessibilityService : AccessibilityService() {

    companion object {
        private const val TAG = "LinkProtectionService"
        private val URL_PATTERN = Pattern.compile(
            "(https?://|www\\.)[a-zA-Z0-9\\-\\._~:/?#\\[\\]@!$&'()*+,;=]+",
            Pattern.CASE_INSENSITIVE
        )
    }

    private val recentUrls = LinkedHashSet<String>()

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event == null) return

        val packageName = event.packageName?.toString() ?: ""
        val sourceApp = when {
            packageName.contains("whatsapp", ignoreCase = true) -> "WhatsApp"
            packageName.contains("telegram", ignoreCase = true) -> "Telegram"
            packageName.contains("chrome", ignoreCase = true) -> "Chrome"
            packageName.contains("messaging", ignoreCase = true) -> "SMS"
            else -> "App ($packageName)"
        }

        val sourceNode = event.source ?: return
        findAndInspectUrls(sourceNode, sourceApp)
    }

    private fun findAndInspectUrls(node: AccessibilityNodeInfo, sourceApp: String) {
        val text = node.text?.toString() ?: ""
        val contentDesc = node.contentDescription?.toString() ?: ""
        val combined = "$text $contentDesc"

        val matcher = URL_PATTERN.matcher(combined)
        while (matcher.find()) {
            val extractedUrl = matcher.group()
            if (!recentUrls.contains(extractedUrl)) {
                recentUrls.add(extractedUrl)
                if (recentUrls.size > 50) {
                    recentUrls.remove(recentUrls.first())
                }
                inspectUrlWithVeristas(extractedUrl, sourceApp)
            }
        }

        // Recursively inspect child nodes
        for (i in 0 until node.childCount) {
            val child = node.getChild(i)
            if (child != null) {
                findAndInspectUrls(child, sourceApp)
            }
        }
    }

    private fun inspectUrlWithVeristas(url: String, sourceApp: String) {
        Log.d(TAG, "Intercepted link in $sourceApp: $url")

        VeristasApiClient.checkLink(url, sourceApp, object : VeristasApiClient.Callback {
            override fun onSuccess(response: JSONObject) {
                val result = response.optJSONObject("result") ?: return
                val riskLevel = result.optString("risk_level", "GREEN").uppercase()
                val verdict = result.optString("verdict", "")

                if (riskLevel == "RED") {
                    showWarningToast("🚨 VERISTASOS BLOCKED: Phishing / Scam link detected in $sourceApp! Verdict: $verdict")
                } else if (riskLevel == "YELLOW") {
                    showWarningToast("⚠️ VERISTASOS CAUTION: Unverified destination link in $sourceApp ($verdict)")
                }
            }

            override fun onError(error: String) {
                Log.w(TAG, "Failed to audit link with backend: $error")
            }
        })
    }

    private fun showWarningToast(message: String) {
        Handler(Looper.getMainLooper()).post {
            Toast.makeText(applicationContext, message, Toast.LENGTH_LONG).show()
        }
    }

    override fun onInterrupt() {
        Log.w(TAG, "LinkProtectionAccessibilityService interrupted")
    }
}
