package com.veristasos.security;

import android.Manifest;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ComponentName;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.List;

/**
 * PermissionSetupActivity — Mandatory First-Time Security Gate
 *
 * This is the LAUNCHER activity. It blocks the user from accessing the
 * main app until ALL required Android permissions are granted.
 *
 * On Android 13+ sideloaded apps, SMS/Notification are "Restricted Settings".
 * The user must first enable "Allow restricted settings" from App Info
 * before these permissions can be requested via the runtime prompt.
 *
 * FLOW:
 *  Step 0 → "Allow Restricted Settings" (Android 13+ sideloaded only)
 *  Step 1 → SMS & Message Access (READ_SMS, RECEIVE_SMS)
 *  Step 2 → Notification Permission (POST_NOTIFICATIONS, Android 13+)
 *  Step 3 → Universal Link Shield (Accessibility Service)
 *  Step 4 → Download & File Guard (Storage)
 *  Step 5 → Overlay Alert Permission (SYSTEM_ALERT_WINDOW)
 */
public class PermissionSetupActivity extends Activity {

    private static final int PERMISSION_REQ_SMS = 301;
    private static final int PERMISSION_REQ_NOTIFICATIONS = 302;
    private static final int PERMISSION_REQ_STORAGE = 303;
    private static final int OVERLAY_REQUEST_CODE = 304;

    private static final String PREF_NAME = "VeristasOS_Prefs";
    private static final String KEY_SETUP_COMPLETE = "setup_complete_v3";

    // UI references
    private LinearLayout stepsContainer;
    private Button btnGrantCurrent;
    private TextView tvProgress;
    private TextView tvStepTitle;
    private TextView tvStepDesc;
    private TextView tvStepIcon;
    private ProgressBar setupProgress;
    private LinearLayout currentStepCard;

    // Whether we need the restricted settings step
    private boolean needsRestrictedSettingsStep = false;

    // Dynamic step list
    private int totalSteps;
    private String[] stepIcons;
    private String[] stepTitles;
    private String[] stepDescriptions;
    private String[] stepButtonLabels;

    // Current step index
    private int currentStep = 0;

    // Track SMS attempt failures for restricted settings detection
    private int smsAttemptCount = 0;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);

        // Check if setup was already completed
        SharedPreferences prefs = getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        if (prefs.getBoolean(KEY_SETUP_COMPLETE, false)) {
            launchMainActivity();
            return;
        }

        // Style status bar
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Window window = getWindow();
            window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
            window.setStatusBarColor(0xFF0A0B0E);
            window.setNavigationBarColor(0xFF0A0B0E);
        }

        // Determine if we need the restricted settings step
        // Android 13+ sideloaded apps need this for SMS/Notification permissions
        needsRestrictedSettingsStep = (Build.VERSION.SDK_INT >= 33);

        buildStepDefinitions();
        buildSetupUI();
        findCurrentStep();
        updateStepUI();
    }

    @Override
    protected void onResume() {
        super.onResume();
        // Re-check after returning from settings
        if (stepsContainer != null) {
            findCurrentStep();
            if (currentStep >= totalSteps) {
                onSetupComplete();
            } else {
                updateStepUI();
            }
        }
    }

    private void buildStepDefinitions() {
        if (needsRestrictedSettingsStep) {
            totalSteps = 6;
            stepIcons = new String[]{"🔓", "💬", "🔔", "🔗", "📂", "🖥️"};
            stepTitles = new String[]{
                "Allow Restricted Settings",
                "SMS & Message Access",
                "Notification Permission",
                "Universal Link Shield (Accessibility)",
                "Download & File Guard",
                "Overlay Alert Permission"
            };
            stepDescriptions = new String[]{
                "Since this app was installed via APK (not Play Store), Android blocks sensitive permissions by default.\n\n" +
                "You must first allow restricted settings:\n\n" +
                "1. Tap the button below to open App Info\n" +
                "2. Tap the ⋮ (three dots) menu at top-right\n" +
                "3. Select \"Allow restricted settings\"\n" +
                "4. Confirm with your PIN/fingerprint\n" +
                "5. Come back to this app",

                "VeristasOS needs to read your incoming SMS messages to detect banking fraud, phishing attempts, and OTP scams in real-time. Without this, message protection cannot work.",

                "Allow VeristasOS to show you instant security warnings when a threat is detected — like a phishing SMS or dangerous download.",

                "This critical permission allows VeristasOS to intercept and scan every link you tap across ALL apps (WhatsApp, Chrome, Telegram, etc.) BEFORE it opens.\n\n" +
                "💡 Xiaomi / HyperOS / MIUI Tip: If settings shows 'Not working. Tap for info', tap it, turn the switch OFF and then ON again to activate it. You can also tap 'Continue to Dashboard' below at any time.",

                "VeristasOS needs storage access to scan documents, PDFs, and APK files before you open or install them. This prevents malware from entering your device.",

                "This allows VeristasOS to show warning pop-ups on top of other apps when a dangerous link or file is detected, even if VeristasOS is in the background."
            };
            stepButtonLabels = new String[]{
                "🔓 Open App Info Settings",
                "✅ Grant SMS Permission",
                "✅ Grant Notification Permission",
                "🔗 Open Accessibility Settings",
                "✅ Grant Storage Permission",
                "🖥️ Open Overlay Settings"
            };
        } else {
            totalSteps = 5;
            stepIcons = new String[]{"💬", "🔔", "🔗", "📂", "🖥️"};
            stepTitles = new String[]{
                "SMS & Message Access",
                "Notification Permission",
                "Universal Link Shield (Accessibility)",
                "Download & File Guard",
                "Overlay Alert Permission"
            };
            stepDescriptions = new String[]{
                "VeristasOS needs to read your incoming SMS messages to detect banking fraud, phishing attempts, and OTP scams in real-time. Without this, message protection cannot work.",
                "Allow VeristasOS to show you instant security warnings when a threat is detected — like a phishing SMS or dangerous download.",
                "This critical permission allows VeristasOS to intercept and scan every link you tap across ALL apps (WhatsApp, Chrome, Telegram, etc.) BEFORE it opens.\n\n" +
                "💡 Xiaomi / HyperOS / MIUI Tip: If settings shows 'Not working. Tap for info', tap it, turn the switch OFF and then ON again to activate it. You can also tap 'Continue to Dashboard' below at any time.",
                "VeristasOS needs storage access to scan documents, PDFs, and APK files before you open or install them. This prevents malware from entering your device.",
                "This allows VeristasOS to show warning pop-ups on top of other apps when a dangerous link or file is detected, even if VeristasOS is in the background."
            };
            stepButtonLabels = new String[]{
                "✅ Grant SMS Permission",
                "✅ Grant Notification Permission",
                "🔗 Open Accessibility Settings",
                "✅ Grant Storage Permission",
                "🖥️ Open Overlay Settings"
            };
        }
    }

    private void buildSetupUI() {
        ScrollView scrollView = new ScrollView(this);
        scrollView.setBackgroundColor(0xFF0A0B0E);
        scrollView.setFillViewport(true);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(dp(24), dp(48), dp(24), dp(32));

        // ── TOP SHIELD ICON ──
        TextView shieldIcon = new TextView(this);
        shieldIcon.setText("🛡️");
        shieldIcon.setTextSize(56f);
        shieldIcon.setGravity(Gravity.CENTER);
        root.addView(shieldIcon, fullWidthParams(dp(8)));

        // ── APP TITLE ──
        TextView title = new TextView(this);
        title.setText("VeristasOS Mobile Guard");
        title.setTextSize(22f);
        title.setTextColor(0xFF00F0FF);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        root.addView(title, fullWidthParams(dp(4)));

        // ── SUBTITLE ──
        TextView subtitle = new TextView(this);
        subtitle.setText("First-Time Security Setup");
        subtitle.setTextSize(14f);
        subtitle.setTextColor(0xFF94A3B8);
        subtitle.setGravity(Gravity.CENTER);
        root.addView(subtitle, fullWidthParams(dp(4)));

        // ── DESCRIPTION ──
        TextView desc = new TextView(this);
        desc.setText("To protect your device from fraud, phishing & malware, VeristasOS needs the following permissions. Each one is essential — the app cannot function without them.");
        desc.setTextSize(12.5f);
        desc.setTextColor(0xFF64748B);
        desc.setGravity(Gravity.CENTER);
        desc.setLineSpacing(4f, 1f);
        root.addView(desc, fullWidthParams(dp(20)));

        // ── PROGRESS BAR ──
        setupProgress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        setupProgress.setMax(totalSteps);
        setupProgress.setProgress(0);
        LinearLayout.LayoutParams progParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(6)
        );
        progParams.bottomMargin = dp(6);
        root.addView(setupProgress, progParams);

        // ── PROGRESS TEXT ──
        tvProgress = new TextView(this);
        tvProgress.setTextSize(12f);
        tvProgress.setTextColor(0xFF94A3B8);
        tvProgress.setGravity(Gravity.CENTER);
        root.addView(tvProgress, fullWidthParams(dp(16)));

        // ── CURRENT STEP CARD ──
        currentStepCard = new LinearLayout(this);
        currentStepCard.setOrientation(LinearLayout.VERTICAL);
        currentStepCard.setGravity(Gravity.CENTER);
        currentStepCard.setPadding(dp(20), dp(24), dp(20), dp(24));

        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setCornerRadius(dp(16));
        cardBg.setColor(0xFF161820);
        cardBg.setStroke(dp(1), 0xFF1E293B);
        currentStepCard.setBackground(cardBg);

        // Step Icon
        tvStepIcon = new TextView(this);
        tvStepIcon.setTextSize(48f);
        tvStepIcon.setGravity(Gravity.CENTER);
        currentStepCard.addView(tvStepIcon, fullWidthParams(dp(12)));

        // Step Title
        tvStepTitle = new TextView(this);
        tvStepTitle.setTextSize(17f);
        tvStepTitle.setTextColor(0xFFE2E8F0);
        tvStepTitle.setTypeface(Typeface.DEFAULT_BOLD);
        tvStepTitle.setGravity(Gravity.CENTER);
        currentStepCard.addView(tvStepTitle, fullWidthParams(dp(8)));

        // Step Description
        tvStepDesc = new TextView(this);
        tvStepDesc.setTextSize(13f);
        tvStepDesc.setTextColor(0xFF94A3B8);
        tvStepDesc.setGravity(Gravity.CENTER);
        tvStepDesc.setLineSpacing(4f, 1f);
        currentStepCard.addView(tvStepDesc, fullWidthParams(dp(20)));

        // Grant Button
        btnGrantCurrent = new Button(this);
        btnGrantCurrent.setText("Grant Permission");
        btnGrantCurrent.setTextColor(0xFF000000);
        btnGrantCurrent.setTypeface(Typeface.DEFAULT_BOLD);
        btnGrantCurrent.setTextSize(14f);
        btnGrantCurrent.setPadding(dp(24), dp(14), dp(24), dp(14));
        btnGrantCurrent.setAllCaps(false);

        GradientDrawable btnBg = new GradientDrawable();
        btnBg.setCornerRadius(dp(12));
        btnBg.setColor(0xFF00F0FF);
        btnGrantCurrent.setBackground(btnBg);

        LinearLayout.LayoutParams btnParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        );
        currentStepCard.addView(btnGrantCurrent, btnParams);

        btnGrantCurrent.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                grantCurrentStep();
            }
        });

        Button btnSkipToDashboard = new Button(this);
        btnSkipToDashboard.setText("⚡ Continue to VeristasOS Dashboard");
        btnSkipToDashboard.setTextColor(0xFF00F0FF);
        btnSkipToDashboard.setBackgroundColor(0x00000000);
        btnSkipToDashboard.setTextSize(13f);
        btnSkipToDashboard.setTypeface(Typeface.DEFAULT_BOLD);
        btnSkipToDashboard.setPadding(dp(16), dp(10), dp(16), dp(10));
        btnSkipToDashboard.setAllCaps(false);
        LinearLayout.LayoutParams skipParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        );
        skipParams.topMargin = dp(8);
        btnSkipToDashboard.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                onSetupComplete();
            }
        });
        currentStepCard.addView(btnSkipToDashboard, skipParams);

        LinearLayout.LayoutParams cardParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        );
        cardParams.bottomMargin = dp(16);
        root.addView(currentStepCard, cardParams);

        // ── COMPLETED STEPS CONTAINER ──
        stepsContainer = new LinearLayout(this);
        stepsContainer.setOrientation(LinearLayout.VERTICAL);
        root.addView(stepsContainer, new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ));

        // ── SKIP WARNING ──
        TextView warning = new TextView(this);
        warning.setText("⚠️ All permissions are mandatory. VeristasOS cannot protect your device without them.");
        warning.setTextSize(11f);
        warning.setTextColor(0xFFF59E0B);
        warning.setGravity(Gravity.CENTER);
        warning.setPadding(dp(16), dp(16), dp(16), dp(16));
        LinearLayout.LayoutParams warnParams = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        );
        warnParams.topMargin = dp(8);
        root.addView(warning, warnParams);

        scrollView.addView(root);
        setContentView(scrollView);
    }

    // ═══════════════════════════════════════════════════════════
    //  STEP TRACKING: Finds first incomplete step
    // ═══════════════════════════════════════════════════════════
    private void findCurrentStep() {
        currentStep = 0;
        if (needsRestrictedSettingsStep) {
            // Step 0: Restricted settings — we consider it done if SMS can be granted
            // We check this by trying to verify if restricted settings are allowed
            if (isRestrictedSettingsAllowed()) currentStep++;
            else return;
        }

        // SMS step
        if (isSmsPermissionGranted()) currentStep++;
        else return;

        // Notification step
        if (isNotificationPermissionGranted()) currentStep++;
        else return;

        // Accessibility step
        if (isAccessibilityServiceEnabled()) currentStep++;
        else return;

        // Storage step
        if (isStoragePermissionGranted()) currentStep++;
        else return;

        // Overlay step
        if (isOverlayPermissionGranted()) currentStep++;
    }

    private void updateStepUI() {
        if (currentStep >= totalSteps) {
            onSetupComplete();
            return;
        }

        setupProgress.setProgress(currentStep);
        tvProgress.setText("Step " + (currentStep + 1) + " of " + totalSteps + " — " + (totalSteps - currentStep) + " remaining");

        tvStepIcon.setText(stepIcons[currentStep]);
        tvStepTitle.setText(stepTitles[currentStep]);
        tvStepDesc.setText(stepDescriptions[currentStep]);
        btnGrantCurrent.setText(stepButtonLabels[currentStep]);

        // Rebuild completed steps list
        stepsContainer.removeAllViews();
        for (int i = 0; i < currentStep; i++) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(dp(14), dp(10), dp(14), dp(10));

            GradientDrawable rowBg = new GradientDrawable();
            rowBg.setCornerRadius(dp(10));
            rowBg.setColor(0xFF0F1A10);
            rowBg.setStroke(1, 0xFF10B981);
            row.setBackground(rowBg);

            TextView check = new TextView(this);
            check.setText("✅");
            check.setTextSize(16f);
            check.setPadding(0, 0, dp(10), 0);
            row.addView(check);

            TextView label = new TextView(this);
            label.setText(stepTitles[i]);
            label.setTextSize(13f);
            label.setTextColor(0xFF10B981);
            label.setTypeface(Typeface.DEFAULT_BOLD);
            row.addView(label);

            LinearLayout.LayoutParams rowParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            );
            rowParams.bottomMargin = dp(6);
            stepsContainer.addView(row, rowParams);
        }
    }

    private void grantCurrentStep() {
        if (needsRestrictedSettingsStep) {
            switch (currentStep) {
                case 0: openRestrictedSettings(); break;
                case 1: requestSmsPermission(); break;
                case 2: requestNotificationPermission(); break;
                case 3: openAccessibilitySettings(); break;
                case 4: requestStoragePermission(); break;
                case 5: requestOverlayPermission(); break;
            }
        } else {
            switch (currentStep) {
                case 0: requestSmsPermission(); break;
                case 1: requestNotificationPermission(); break;
                case 2: openAccessibilitySettings(); break;
                case 3: requestStoragePermission(); break;
                case 4: requestOverlayPermission(); break;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════
    //  STEP 0 (Android 13+ sideload): RESTRICTED SETTINGS
    // ═══════════════════════════════════════════════════════════
    private boolean isRestrictedSettingsAllowed() {
        // On Android 13+, if SMS permission is already granted, restricted settings are clearly allowed
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            if (checkSelfPermission(Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED) {
                return true;
            }
        }
        // We check SharedPreferences to see if user confirmed they did this step
        SharedPreferences prefs = getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        return prefs.getBoolean("restricted_settings_done", false);
    }

    private void openRestrictedSettings() {
        Toast.makeText(this,
            "Tap ⋮ (three dots) at top-right → \"Allow restricted settings\" → Confirm",
            Toast.LENGTH_LONG).show();

        try {
            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.fromParts("package", getPackageName(), null));
            startActivity(intent);
        } catch (Exception e) {
            startActivity(new Intent(Settings.ACTION_SETTINGS));
        }

        // Mark as attempted — when user returns, we'll try SMS and if it works, we proceed
        SharedPreferences prefs = getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        prefs.edit().putBoolean("restricted_settings_done", true).apply();
    }

    // ═══════════════════════════════════════════════════════════
    //  SMS PERMISSIONS
    // ═══════════════════════════════════════════════════════════
    private boolean isSmsPermissionGranted() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            return checkSelfPermission(Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED
                && checkSelfPermission(Manifest.permission.RECEIVE_SMS) == PackageManager.PERMISSION_GRANTED;
        }
        return true;
    }

    private void requestSmsPermission() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            smsAttemptCount++;
            requestPermissions(new String[]{
                Manifest.permission.READ_SMS,
                Manifest.permission.RECEIVE_SMS
            }, PERMISSION_REQ_SMS);
        } else {
            advanceStep();
        }
    }

    // ═══════════════════════════════════════════════════════════
    //  NOTIFICATION PERMISSION (Android 13+)
    // ═══════════════════════════════════════════════════════════
    private boolean isNotificationPermissionGranted() {
        if (Build.VERSION.SDK_INT >= 33) {
            return checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
        }
        return true;
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33) {
            requestPermissions(new String[]{
                Manifest.permission.POST_NOTIFICATIONS
            }, PERMISSION_REQ_NOTIFICATIONS);
        } else {
            advanceStep();
        }
    }

    // ═══════════════════════════════════════════════════════════
    //  ACCESSIBILITY SERVICE
    // ═══════════════════════════════════════════════════════════
    private boolean isAccessibilityServiceEnabled() {
        AccessibilityManager am = (AccessibilityManager) getSystemService(Context.ACCESSIBILITY_SERVICE);
        if (am == null) return false;

        List<AccessibilityServiceInfo> enabledServices =
            am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK);

        ComponentName targetService = new ComponentName(this,
            com.veristasos.security.services.LinkProtectionAccessibilityService.class);

        for (AccessibilityServiceInfo info : enabledServices) {
            ServiceInfo serviceInfo = info.getResolveInfo().serviceInfo;
            ComponentName enabledComponent = new ComponentName(
                serviceInfo.packageName, serviceInfo.name
            );
            if (enabledComponent.equals(targetService)) {
                return true;
            }
        }
        return false;
    }

    private void openAccessibilitySettings() {
        Toast.makeText(this,
            "Find \"VeristasOS Universal Link Shield\" → turn it ON",
            Toast.LENGTH_LONG).show();
        Intent intent = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
        startActivity(intent);
    }

    // ═══════════════════════════════════════════════════════════
    //  STORAGE / FILE ACCESS
    // ═══════════════════════════════════════════════════════════
    private boolean isStoragePermissionGranted() {
        if (Build.VERSION.SDK_INT >= 30) {
            // Android 11+: Scoped storage — no blanket permission needed
            return true;
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            return checkSelfPermission(Manifest.permission.READ_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
        }
        return true;
    }

    private void requestStoragePermission() {
        if (Build.VERSION.SDK_INT >= 30) {
            advanceStep();
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            requestPermissions(new String[]{
                Manifest.permission.READ_EXTERNAL_STORAGE
            }, PERMISSION_REQ_STORAGE);
        } else {
            advanceStep();
        }
    }

    // ═══════════════════════════════════════════════════════════
    //  OVERLAY (DRAW OVER OTHER APPS)
    // ═══════════════════════════════════════════════════════════
    private boolean isOverlayPermissionGranted() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            return Settings.canDrawOverlays(this);
        }
        return true;
    }

    private void requestOverlayPermission() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName()));
            startActivityForResult(intent, OVERLAY_REQUEST_CODE);
        } else {
            advanceStep();
        }
    }

    // ═══════════════════════════════════════════════════════════
    //  PERMISSION CALLBACKS
    // ═══════════════════════════════════════════════════════════
    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);

        boolean allGranted = true;
        for (int result : grantResults) {
            if (result != PackageManager.PERMISSION_GRANTED) {
                allGranted = false;
                break;
            }
        }

        if (allGranted) {
            advanceStep();
        } else {
            // Check if this is the SMS step and it got blocked by restricted settings
            if (requestCode == PERMISSION_REQ_SMS && needsRestrictedSettingsStep) {
                showRestrictedSettingsBlockedDialog();
            } else {
                showDeniedDialog();
            }
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == OVERLAY_REQUEST_CODE) {
            if (isOverlayPermissionGranted()) {
                advanceStep();
            } else {
                showDeniedDialog();
            }
        }
    }

    /**
     * Shows a special dialog when SMS permission is blocked due to Android 13+
     * Restricted Settings not being allowed yet.
     */
    private void showRestrictedSettingsBlockedDialog() {
        new AlertDialog.Builder(this)
            .setTitle("🔓 Restricted Settings Required")
            .setMessage(
                "Android has blocked this permission because the app was installed via APK.\n\n" +
                "To fix this:\n\n" +
                "1. Tap \"Open App Settings\" below\n" +
                "2. Tap the ⋮ (three dots) at the top-right corner\n" +
                "3. Select \"Allow restricted settings\"\n" +
                "4. Confirm with your PIN / fingerprint / pattern\n" +
                "5. Come back here and try again\n\n" +
                "This is a one-time Android security step."
            )
            .setPositiveButton("Open App Settings", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    try {
                        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                        intent.setData(Uri.fromParts("package", getPackageName(), null));
                        startActivity(intent);
                    } catch (Exception e) {
                        startActivity(new Intent(Settings.ACTION_SETTINGS));
                    }
                }
            })
            .setNegativeButton("Try Again", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    grantCurrentStep();
                }
            })
            .setCancelable(false)
            .show();
    }

    private void showDeniedDialog() {
        String stepName = (currentStep < totalSteps) ? stepTitles[currentStep] : "this permission";
        new AlertDialog.Builder(this)
            .setTitle("🛡️ Permission Required")
            .setMessage("\"" + stepName + "\" is mandatory for VeristasOS to protect your device.\n\n" +
                "Without this permission, security features will NOT work. " +
                "Please grant it to continue setup.")
            .setPositiveButton("Grant Again", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    grantCurrentStep();
                }
            })
            .setNeutralButton("Open App Settings", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    try {
                        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                        intent.setData(Uri.fromParts("package", getPackageName(), null));
                        startActivity(intent);
                    } catch (Exception e) {
                        startActivity(new Intent(Settings.ACTION_SETTINGS));
                    }
                }
            })
            .setCancelable(false)
            .show();
    }

    private void advanceStep() {
        findCurrentStep();
        if (currentStep >= totalSteps) {
            onSetupComplete();
        } else {
            updateStepUI();
        }
    }

    private boolean allCorePermissionsGranted() {
        return isSmsPermissionGranted()
            && isNotificationPermissionGranted()
            && isAccessibilityServiceEnabled()
            && isStoragePermissionGranted()
            && isOverlayPermissionGranted();
    }

    private void onSetupComplete() {
        SharedPreferences prefs = getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        prefs.edit().putBoolean(KEY_SETUP_COMPLETE, true).apply();

        Toast.makeText(this, "🛡️ VeristasOS Security Setup Complete!", Toast.LENGTH_LONG).show();
        launchMainActivity();
    }

    private void launchMainActivity() {
        Intent intent = new Intent(this, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_NEW_TASK);
        startActivity(intent);
        finish();
    }

    @Override
    public void onBackPressed() {
        new AlertDialog.Builder(this)
            .setTitle("🛡️ Setup Required")
            .setMessage("You must complete all permission steps before using VeristasOS. " +
                "Your device cannot be protected without these permissions.\n\n" +
                "Do you want to exit the app?")
            .setPositiveButton("Continue Setup", null)
            .setNegativeButton("Exit App", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    finishAffinity();
                }
            })
            .setCancelable(false)
            .show();
    }

    // ── UTILITY ──
    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private LinearLayout.LayoutParams fullWidthParams(int bottomMargin) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.bottomMargin = bottomMargin;
        return params;
    }
}
