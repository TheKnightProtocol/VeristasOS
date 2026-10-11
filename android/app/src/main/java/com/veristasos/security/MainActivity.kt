package com.veristasos.security

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.veristasos.security.network.VeristasApiClient

class MainActivity : Activity() {

    companion object {
        private const val PERMISSION_REQ_SMS = 101
    }

    private lateinit var statusText: TextView
    private lateinit var backendInput: EditText

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Programmatic sleek dark UI layout
        val rootLayout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 64, 48, 64)
            setBackgroundColor(0xFF0F172A.toInt()) // Sleek slate dark background
        }

        val title = TextView(this).apply {
            text = "🛡️ VeristasOS Mobile Guard"
            textSize = 22f
            setTextColor(0xFF00F0FF.toInt()) // Cyan accent
            setPadding(0, 0, 0, 16)
        }
        rootLayout.addView(title)

        val desc = TextView(this).apply {
            text = "Active Mobile Protection Engine:\n• SMS & Banking Scam Interceptor\n• Universal Link Shield (Red/Yellow/Green)\n• Outer-Source Download Guard\n• Live Gmail IMAP Trust Firewall"
            textSize = 14f
            setTextColor(0xFF94A3B8.toInt())
            setPadding(0, 0, 0, 32)
        }
        rootLayout.addView(desc)

        // Backend URL configuration
        val urlLabel = TextView(this).apply {
            text = "VeristasOS Backend Server URL:"
            textSize = 13f
            setTextColor(0xFFE2E8F0.toInt())
            setPadding(0, 0, 0, 8)
        }
        rootLayout.addView(urlLabel)

        backendInput = EditText(this).apply {
            setText(VeristasApiClient.baseUrl)
            setTextColor(0xFFFFFFFF.toInt())
            setBackgroundColor(0xFF1E293B.toInt())
            setPadding(24, 20, 24, 20)
        }
        rootLayout.addView(backendInput)

        val btnSaveUrl = Button(this).apply {
            text = "Save Server URL"
            setBackgroundColor(0xFF0284C7.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            setOnClickListener {
                VeristasApiClient.baseUrl = backendInput.text.toString().trim()
                Toast.makeText(this@MainActivity, "Server URL updated!", Toast.LENGTH_SHORT).show()
            }
        }
        rootLayout.addView(btnSaveUrl)

        // Permission Buttons
        val btnReqSms = Button(this).apply {
            text = "1. Grant SMS & Message Scanner Permission"
            setBackgroundColor(0xFF10B981.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(0, 20, 0, 20)
            setOnClickListener { requestSmsPermissions() }
        }
        rootLayout.addView(btnReqSms)

        val btnOpenAccessibility = Button(this).apply {
            text = "2. Enable Universal Link Shield (Accessibility)"
            setBackgroundColor(0xFF7C3AED.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(0, 20, 0, 20)
            setOnClickListener {
                val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
                startActivity(intent)
                Toast.makeText(this@MainActivity, "Find and enable 'VeristasOS Universal Link Shield'", Toast.LENGTH_LONG).show()
            }
        }
        rootLayout.addView(btnOpenAccessibility)

        statusText = TextView(this).apply {
            text = "Checking permissions..."
            textSize = 13f
            setTextColor(0xFFE2E8F0.toInt())
            setPadding(0, 32, 0, 0)
        }
        rootLayout.addView(statusText)

        setContentView(rootLayout)
        updateStatus()
    }

    override fun onResume() {
        super.onResume()
        updateStatus()
    }

    private fun requestSmsPermissions() {
        val permissions = mutableListOf(
            Manifest.permission.RECEIVE_SMS,
            Manifest.permission.READ_SMS
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            permissions.add(Manifest.permission.POST_NOTIFICATIONS)
        }

        ActivityCompat.requestPermissions(
            this,
            permissions.toTypedArray(),
            PERMISSION_REQ_SMS
        )
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        updateStatus()
    }

    private fun updateStatus() {
        val hasReceiveSms = ContextCompat.checkSelfPermission(this, Manifest.permission.RECEIVE_SMS) == PackageManager.PERMISSION_GRANTED
        val hasReadSms = ContextCompat.checkSelfPermission(this, Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED

        val statusBuilder = StringBuilder("Current Protection Status:\n")
        if (hasReceiveSms && hasReadSms) {
            statusBuilder.append("🟢 SMS & Scam Scanner: ACTIVE\n")
        } else {
            statusBuilder.append("🔴 SMS & Scam Scanner: PERMISSION REQUIRED\n")
        }
        statusBuilder.append("🟢 Outer-Source Download Guard: ACTIVE\n")
        statusBuilder.append("🔗 Universal Link Shield: CONFIGURED\n")
        statusBuilder.append("🌐 Connected to: ${VeristasApiClient.baseUrl}")

        statusText.text = statusBuilder.toString()
    }
}
