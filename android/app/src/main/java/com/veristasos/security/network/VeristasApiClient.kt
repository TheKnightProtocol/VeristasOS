package com.veristasos.security.network

import android.os.Handler
import android.os.Looper
import android.util.Log
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

object VeristasApiClient {
    private const val TAG = "VeristasApiClient"
    
    // Default URL: 10.0.2.2 is host loopback for Android Emulator, 127.0.0.1 on device or LAN IP
    var baseUrl: String = "http://10.0.2.2:8000"
    private val executor = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())

    interface Callback {
        fun onSuccess(response: JSONObject)
        fun onError(error: String)
    }

    private fun postJson(endpoint: String, payload: JSONObject, callback: Callback?) {
        executor.execute {
            var conn: HttpURLConnection? = null
            try {
                val fullUrl = "$baseUrl$endpoint"
                val url = URL(fullUrl)
                conn = url.openConnection() as HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json; utf-8")
                conn.setRequestProperty("Accept", "application/json")
                conn.connectTimeout = 5000
                conn.readTimeout = 5000
                conn.doOutput = true

                val inputBytes = payload.toString().toByteArray(Charsets.UTF_8)
                val os: OutputStream = conn.outputStream
                os.write(inputBytes, 0, inputBytes.size)
                os.flush()
                os.close()

                val responseCode = conn.responseCode
                val stream = if (responseCode in 200..299) conn.inputStream else conn.errorStream
                val reader = BufferedReader(InputStreamReader(stream, Charsets.UTF_8))
                val sb = StringBuilder()
                var line: String?
                while (reader.readLine().also { line = it } != null) {
                    sb.append(line)
                }
                reader.close()

                val jsonResponse = JSONObject(sb.toString())
                mainHandler.post { callback?.onSuccess(jsonResponse) }
            } catch (e: Exception) {
                Log.e(TAG, "Request to $endpoint failed: ${e.message}")
                mainHandler.post { callback?.onError(e.message ?: "Network error") }
            } finally {
                conn?.disconnect()
            }
        }
    }

    fun checkLink(url: String, sourceApp: String, callback: Callback?) {
        val payload = JSONObject().apply {
            put("url", url)
            put("source_app", sourceApp)
            put("user_name", "Android Mobile User")
        }
        postJson("/api/device/check_link", payload, callback)
    }

    fun syncSingleMessage(sender: String, body: String, app: String, callback: Callback?) {
        val msgItem = JSONObject().apply {
            put("sender", sender)
            put("body", body)
            put("app", app)
        }
        val array = JSONArray().apply { put(msgItem) }
        val payload = JSONObject().apply {
            put("messages", array)
            put("user_name", "Android Mobile User")
        }
        postJson("/api/device/sync_messages", payload, callback)
    }

    fun inspectDownload(
        fileName: String,
        sourceUrl: String,
        sourceType: String,
        permissions: List<String>,
        callback: Callback?
    ) {
        val permsArray = JSONArray()
        permissions.forEach { permsArray.put(it) }

        val payload = JSONObject().apply {
            put("file_name", fileName)
            put("source_url", sourceUrl)
            put("source_type", sourceType)
            put("permissions_requested", permsArray)
        }
        postJson("/api/device/inspect_download", payload, callback)
    }
}
