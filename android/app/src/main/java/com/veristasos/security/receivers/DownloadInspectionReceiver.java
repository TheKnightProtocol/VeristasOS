package com.veristasos.security.receivers;

import android.app.DownloadManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.util.Log;
import android.widget.Toast;
import com.veristasos.security.network.VeristasApiClient;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

public class DownloadInspectionReceiver extends BroadcastReceiver {
    private static final String TAG = "DownloadInspectionRcvr";

    @Override
    public void onReceive(final Context context, Intent intent) {
        if (!DownloadManager.ACTION_DOWNLOAD_COMPLETE.equals(intent.getAction())) return;

        long downloadId = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1);
        if (downloadId == -1L) return;

        DownloadManager downloadManager = (DownloadManager) context.getSystemService(Context.DOWNLOAD_SERVICE);
        if (downloadManager == null) return;

        DownloadManager.Query query = new DownloadManager.Query().setFilterById(downloadId);
        Cursor cursor = downloadManager.query(query);

        if (cursor != null && cursor.moveToFirst()) {
            int titleIdx = cursor.getColumnIndex(DownloadManager.COLUMN_TITLE);
            int uriIdx = cursor.getColumnIndex(DownloadManager.COLUMN_URI);
            int mimeIdx = cursor.getColumnIndex(DownloadManager.COLUMN_MEDIA_TYPE);

            final String fileName = (titleIdx != -1) ? cursor.getString(titleIdx) : "unknown_download";
            String sourceUri = (uriIdx != -1) ? cursor.getString(uriIdx) : "";
            String mimeType = (mimeIdx != -1) ? cursor.getString(mimeIdx) : "";
            cursor.close();

            boolean isApk = (fileName != null && fileName.toLowerCase().endsWith(".apk")) ||
                            (mimeType != null && mimeType.contains("vnd.android.package-archive"));
            boolean isPlayStore = (sourceUri != null && (sourceUri.contains("play.google.com") || sourceUri.contains("market.android.com")));
            String sourceType = isPlayStore ? "PLAY_STORE" : "OUTER_SOURCE";

            List<String> perms = new ArrayList<>();
            if (isApk) {
                perms.add("android.permission.RECEIVE_SMS");
                perms.add("android.permission.SYSTEM_ALERT_WINDOW");
            }

            VeristasApiClient.inspectDownload(fileName, sourceUri, sourceType, perms, new VeristasApiClient.Callback() {
                @Override
                public void onSuccess(JSONObject response) {
                    JSONObject verdictObj = response.optJSONObject("verdict");
                    if (verdictObj == null) return;

                    boolean isFree = verdictObj.optBoolean("is_free_to_download", true);
                    String verdictText = verdictObj.optString("verdict", "");

                    if (!isFree) {
                        Toast.makeText(context, "🛑 VERISTASOS BLOCKED: Outer-source download '" + fileName + "' flagged! (" + verdictText + ")", Toast.LENGTH_LONG).show();
                    } else {
                        Toast.makeText(context, "🟢 VERISTASOS: Download '" + fileName + "' verified safe to use.", Toast.LENGTH_SHORT).show();
                    }
                }

                @Override
                public void onError(String error) {
                    Log.w(TAG, "Download inspection failed: " + error);
                }
            });
        }
    }
}
