package com.veristasos.security.receivers

import android.app.DownloadManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import android.widget.Toast
import com.veristasos.security.network.VeristasApiClient
import org.json.JSONObject

class DownloadInspectionReceiver : BroadcastReceiver() {

    companion object {
        private const val TAG = "DownloadInspectionRcvr"
    }

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != DownloadManager.ACTION_DOWNLOAD_COMPLETE) return

        val downloadId = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1)
        if (downloadId == -1L) return

        val downloadManager = context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
        val query = DownloadManager.Query().setFilterById(downloadId)
        val cursor = downloadManager.query(query)

        if (cursor != null && cursor.moveToFirst()) {
            val titleIdx = cursor.getColumnIndex(DownloadManager.COLUMN_TITLE)
            val uriIdx = cursor.getColumnIndex(DownloadManager.COLUMN_URI)
            val mimeIdx = cursor.getColumnIndex(DownloadManager.COLUMN_MEDIA_TYPE)

            val fileName = if (titleIdx != -1) cursor.getString(titleIdx) else "unknown_download"
            val sourceUri = if (uriIdx != -1) cursor.getString(uriIdx) else ""
            val mimeType = if (mimeIdx != -1) cursor.getString(mimeIdx) else ""
            cursor.close()

            val isApk = fileName.endsWith(".apk", ignoreCase = true) || mimeType.contains("vnd.android.package-archive")
            val isPlayStore = sourceUri.contains("play.google.com") || sourceUri.contains("market.android.com")
            val sourceType = if (isPlayStore) "PLAY_STORE" else "OUTER_SOURCE"

            Log.d(TAG, "Completed download: $fileName from $sourceUri (Type: $sourceType)")

            // Inspect with VeristasOS backend
            VeristasApiClient.inspectDownload(
                fileName = fileName,
                sourceUrl = sourceUri,
                sourceType = sourceType,
                permissions = if (isApk) listOf(
                    "android.permission.RECEIVE_SMS",
                    "android.permission.SYSTEM_ALERT_WINDOW"
                ) else emptyList(),
                callback = object : VeristasApiClient.Callback {
                    override fun onSuccess(response: JSONObject) {
                        val verdictObj = response.optJSONObject("verdict") ?: return
                        val isFree = verdictObj.optBoolean("is_free_to_download", true)
                        val verdictText = verdictObj.optString("verdict", "")

                        if (!isFree) {
                            Toast.makeText(
                                context,
                                "🛑 VERISTASOS BLOCKED: Outer-source download '$fileName' flagged as dangerous! ($verdictText)",
                                Toast.LENGTH_LONG
                            ).show()
                        } else {
                            Toast.makeText(
                                context,
                                "🟢 VERISTASOS: Download '$fileName' verified safe to use.",
                                Toast.LENGTH_SHORT
                            ).show()
                        }
                    }

                    override fun onError(error: String) {
                        Log.w(TAG, "Download inspection backend failed: $error")
                    }
                }
            )
        }
    }
}
