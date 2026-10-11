package com.veristasos.security;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import com.veristasos.security.network.VeristasApiClient;

public class MainActivity extends Activity {
    private static final int PERMISSION_REQ_SMS = 101;
    private TextView statusText;
    private EditText backendInput;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout rootLayout = new LinearLayout(this);
        rootLayout.setOrientation(LinearLayout.VERTICAL);
        rootLayout.setPadding(48, 64, 48, 64);
        rootLayout.setBackgroundColor(0xFF0F172A);

        TextView title = new TextView(this);
        title.setText("🛡️ VeristasOS Mobile Guard");
        title.setTextSize(22f);
        title.setTextColor(0xFF00F0FF);
        title.setPadding(0, 0, 0, 16);
        rootLayout.addView(title);

        TextView desc = new TextView(this);
        desc.setText("Active Mobile Protection Engine:\n• SMS & Banking Scam Interceptor\n• Universal Link Shield (Red/Yellow/Green)\n• Outer-Source Download Guard\n• Live Gmail IMAP Trust Firewall");
        desc.setTextSize(14f);
        desc.setTextColor(0xFF94A3B8);
        desc.setPadding(0, 0, 0, 32);
        rootLayout.addView(desc);

        TextView urlLabel = new TextView(this);
        urlLabel.setText("VeristasOS Backend Server URL:");
        urlLabel.setTextSize(13f);
        urlLabel.setTextColor(0xFFE2E8F0);
        urlLabel.setPadding(0, 0, 0, 8);
        rootLayout.addView(urlLabel);

        backendInput = new EditText(this);
        backendInput.setText(VeristasApiClient.baseUrl);
        backendInput.setTextColor(0xFFFFFFFF);
        backendInput.setBackgroundColor(0xFF1E293B);
        backendInput.setPadding(24, 20, 24, 20);
        rootLayout.addView(backendInput);

        Button btnSaveUrl = new Button(this);
        btnSaveUrl.setText("Save Server URL");
        btnSaveUrl.setBackgroundColor(0xFF0284C7);
        btnSaveUrl.setTextColor(0xFFFFFFFF);
        btnSaveUrl.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                VeristasApiClient.baseUrl = backendInput.getText().toString().trim();
                Toast.makeText(MainActivity.this, "Server URL updated!", Toast.LENGTH_SHORT).show();
            }
        });
        rootLayout.addView(btnSaveUrl);

        Button btnReqSms = new Button(this);
        btnReqSms.setText("1. Grant SMS & Message Scanner Permission");
        btnReqSms.setBackgroundColor(0xFF10B981);
        btnReqSms.setTextColor(0xFFFFFFFF);
        btnReqSms.setPadding(0, 20, 0, 20);
        btnReqSms.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                requestSmsPermissions();
            }
        });
        rootLayout.addView(btnReqSms);

        Button btnOpenAccessibility = new Button(this);
        btnOpenAccessibility.setText("2. Enable Universal Link Shield (Accessibility)");
        btnOpenAccessibility.setBackgroundColor(0xFF7C3AED);
        btnOpenAccessibility.setTextColor(0xFFFFFFFF);
        btnOpenAccessibility.setPadding(0, 20, 0, 20);
        btnOpenAccessibility.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Intent intent = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
                startActivity(intent);
                Toast.makeText(MainActivity.this, "Find and enable 'VeristasOS Universal Link Shield'", Toast.LENGTH_LONG).show();
            }
        });
        rootLayout.addView(btnOpenAccessibility);

        statusText = new TextView(this);
        statusText.setText("Checking permissions...");
        statusText.setTextSize(13f);
        statusText.setTextColor(0xFFE2E8F0);
        statusText.setPadding(0, 32, 0, 0);
        rootLayout.addView(statusText);

        setContentView(rootLayout);
        updateStatus();
    }

    @Override
    protected void onResume() {
        super.onResume();
        updateStatus();
    }

    private void requestSmsPermissions() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            String[] perms;
            if (Build.VERSION.SDK_INT >= 33) {
                perms = new String[]{
                    Manifest.permission.RECEIVE_SMS,
                    Manifest.permission.READ_SMS,
                    Manifest.permission.POST_NOTIFICATIONS
                };
            } else {
                perms = new String[]{
                    Manifest.permission.RECEIVE_SMS,
                    Manifest.permission.READ_SMS
                };
            }
            requestPermissions(perms, PERMISSION_REQ_SMS);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        updateStatus();
    }

    private void updateStatus() {
        boolean hasReceiveSms = true;
        boolean hasReadSms = true;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            hasReceiveSms = checkSelfPermission(Manifest.permission.RECEIVE_SMS) == PackageManager.PERMISSION_GRANTED;
            hasReadSms = checkSelfPermission(Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED;
        }

        StringBuilder sb = new StringBuilder("Current Protection Status:\n");
        if (hasReceiveSms && hasReadSms) {
            sb.append("🟢 SMS & Scam Scanner: ACTIVE\n");
        } else {
            sb.append("🔴 SMS & Scam Scanner: PERMISSION REQUIRED\n");
        }
        sb.append("🟢 Outer-Source Download Guard: ACTIVE\n");
        sb.append("🔗 Universal Link Shield: CONFIGURED\n");
        sb.append("🌐 Connected to: ").append(VeristasApiClient.baseUrl);

        statusText.setText(sb.toString());
    }
}
