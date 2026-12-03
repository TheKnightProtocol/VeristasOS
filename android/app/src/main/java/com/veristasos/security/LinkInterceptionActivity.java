package com.veristasos.security;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Vibrator;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import com.veristasos.security.network.VeristasApiClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.net.URI;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * LinkInterceptionActivity — Universal Link Shield & Interceptor
 *
 * Catches any HTTP / HTTPS intent launched from WhatsApp, Telegram, SMS,
 * Gmail, or external apps before redirecting to the mobile browser.
 *
 * Evaluates the target link for:
 *  - Phishing & Banking Impersonation (SBI, HDFC, ICICI, Paytm, etc.)
 *  - High-risk TLDs (.top, .xyz, .click, .loan, etc.)
 *  - Malicious IP destinations & obscuring URL shorteners
 *
 * If RED (Threat / Fraud):
 *  - Strictly BLOCKS the browser from opening.
 *  - Displays full-screen cyber warning modal with threat reasons.
 *
 * If YELLOW (Caution):
 *  - Displays warning with option to abort or proceed.
 *
 * If GREEN (Safe):
 *  - Seamlessly forwards to the user's actual browser without looping.
 */
public class LinkInterceptionActivity extends Activity {

    private static final String TAG = "LinkInterceptor";

    // Known trusted domains for fast-path local heuristic
    private static final Set<String> LOCAL_TRUSTED_DOMAINS = new HashSet<String>(Arrays.asList(
        "google.com", "www.google.com", "youtube.com", "www.youtube.com",
        "wikipedia.org", "en.wikipedia.org", "github.com", "microsoft.com",
        "apple.com", "amazon.in", "amazon.com", "sbi.co.in", "onlinesbi.sbi",
        "hdfcbank.com", "icicibank.com", "axisbank.com", "kotak.com", "pnbindia.in",
        "incometax.gov.in", "uidai.gov.in", "cowin.gov.in", "india.gov.in", "irctc.co.in",
        "flipkart.com", "airtel.in", "jio.com", "t.jio", "paytm.com", "phonepe.com",
        "swiggy.com", "zomato.com", "tatadigital.com", "trycloudflare.com"
    ));

    // High risk TLDs
    private static final Set<String> LOCAL_HIGH_RISK_TLDS = new HashSet<String>(Arrays.asList(
        ".xyz", ".top", ".loan", ".click", ".work", ".gq", ".cf", ".tk", ".ml", ".ga",
        ".buzz", ".monster", ".site", ".online", ".club", ".fit", ".vip", ".cfd", ".icu"
    ));

    // Scam keywords
    private static final String[] LOCAL_SCAM_KEYWORDS = {
        "sbi-kyc", "yono-update", "aadhaar-verify", "pan-link", "free-recharge",
        "lottery-winner", "part-time-job", "telegram-task", "otp-verify", "bank-secure",
        "account-blocked", "claim-bonus", "crypto-double", "customs-clearance", "electricity-bill",
        "kyc-update", "axis-kyc", "hdfc-kyc", "icici-update", "paytm-kyc", "cashback-claim",
        "win-prize", "survey-reward", "loan-approval", "instant-loan", "apk-download", "mod-apk"
    };

    private String targetUrl = "";
    private String sourceApp = "External App";

    // UI elements
    private LinearLayout mainCard;
    private TextView tvStatusIcon;
    private TextView tvStatusTitle;
    private TextView tvVerdict;
    private TextView tvUrlDisplay;
    private TextView tvSourceBadge;
    private LinearLayout reasonsContainer;
    private ProgressBar scanProgress;
    private TextView tvScanNote;
    private LinearLayout actionsContainer;

    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private boolean evaluationFinished = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);

        // Cyber theme window styling
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Window window = getWindow();
            window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
            window.setStatusBarColor(0xFF0B0C10);
            window.setNavigationBarColor(0xFF07080B);
        }

        // Extract and process intent
        processIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        processIntent(intent);
    }

    private void processIntent(Intent intent) {
        targetUrl = "";
        if (intent != null) {
            Uri data = intent.getData();
            if (data != null) {
                targetUrl = data.toString().trim();
            } else if (intent.hasExtra("url")) {
                targetUrl = intent.getStringExtra("url");
            }
            if (intent.hasExtra("source_app") && intent.getStringExtra("source_app") != null) {
                sourceApp = intent.getStringExtra("source_app");
            } else {
                sourceApp = detectSourceApp();
            }
        }

        if (targetUrl == null || targetUrl.isEmpty()) {
            Toast.makeText(this, "No URL specified for Link Shield", Toast.LENGTH_SHORT).show();
            finish();
            return;
        }

        // Normalize URL
        if (!targetUrl.startsWith("http://") && !targetUrl.startsWith("https://")) {
            targetUrl = "https://" + targetUrl;
        }

        // Build UI
        buildUi();

        // Begin Dual-Layer Inspection
        inspectUrl();
    }

    private String detectSourceApp() {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP_MR1) {
                Uri referrer = getReferrer();
                if (referrer != null) {
                    String host = referrer.getHost();
                    if (host != null) {
                        String hLower = host.toLowerCase();
                        if (hLower.contains("whatsapp")) return "WhatsApp";
                        if (hLower.contains("telegram")) return "Telegram";
                        if (hLower.contains("messaging") || hLower.contains("mms") || hLower.contains("sms")) return "SMS";
                        if (hLower.contains("chrome")) return "Chrome";
                        if (hLower.contains("gm") || hLower.contains("email") || hLower.contains("mail")) return "Gmail";
                        if (hLower.contains("instagram")) return "Instagram";
                        if (hLower.contains("twitter") || hLower.contains("com.x")) return "X (Twitter)";
                        if (hLower.contains("facebook") || hLower.contains("katana")) return "Facebook";
                        return host;
                    }
                }
            }

            String callingPkg = getCallingPackage();
            if (callingPkg != null && !callingPkg.isEmpty()) {
                String pLower = callingPkg.toLowerCase();
                if (pLower.contains("whatsapp")) return "WhatsApp";
                if (pLower.contains("telegram")) return "Telegram";
                if (pLower.contains("messaging") || pLower.contains("sms")) return "SMS";
                if (pLower.contains("chrome")) return "Chrome";
                if (pLower.contains("gm")) return "Gmail";
                return callingPkg;
            }
        } catch (Exception ignored) {}
        return "Chat / Browser";
    }

    private void buildUi() {
        FrameLayout rootLayout = new FrameLayout(this);
        rootLayout.setBackgroundColor(0xFF07080B);

        ScrollView scrollView = new ScrollView(this);
        scrollView.setFillViewport(true);

        LinearLayout contentLayout = new LinearLayout(this);
        contentLayout.setOrientation(LinearLayout.VERTICAL);
        contentLayout.setGravity(Gravity.CENTER);
        contentLayout.setPadding(32, 48, 32, 48);

        // Header Title
        TextView tvAppTitle = new TextView(this);
        tvAppTitle.setText("🛡️ VERISTASOS LINK SHIELD");
        tvAppTitle.setTextColor(0xFF00F0FF);
        tvAppTitle.setTextSize(14f);
        tvAppTitle.setTypeface(Typeface.DEFAULT_BOLD);
        tvAppTitle.setGravity(Gravity.CENTER);
        tvAppTitle.setPadding(0, 0, 0, 16);
        contentLayout.addView(tvAppTitle);

        // Main Card
        mainCard = new LinearLayout(this);
        mainCard.setOrientation(LinearLayout.VERTICAL);
        mainCard.setGravity(Gravity.CENTER);
        mainCard.setPadding(32, 32, 32, 32);

        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(0xFF10121A);
        cardBg.setCornerRadius(24f);
        cardBg.setStroke(3, 0xFF1F293D);
        mainCard.setBackground(cardBg);

        // Source Badge
        tvSourceBadge = new TextView(this);
        tvSourceBadge.setText("📱 Tapped from: " + sourceApp);
        tvSourceBadge.setTextColor(0xFF94A3B8);
        tvSourceBadge.setTextSize(12f);
        tvSourceBadge.setTypeface(Typeface.DEFAULT_BOLD);
        tvSourceBadge.setPadding(16, 6, 16, 6);
        GradientDrawable badgeBg = new GradientDrawable();
        badgeBg.setColor(0xFF1E2230);
        badgeBg.setCornerRadius(12f);
        tvSourceBadge.setBackground(badgeBg);
        mainCard.addView(tvSourceBadge);

        // Status Icon
        tvStatusIcon = new TextView(this);
        tvStatusIcon.setText("🛡️");
        tvStatusIcon.setTextSize(48f);
        tvStatusIcon.setGravity(Gravity.CENTER);
        tvStatusIcon.setPadding(0, 24, 0, 12);
        mainCard.addView(tvStatusIcon);

        // Status Title
        tvStatusTitle = new TextView(this);
        tvStatusTitle.setText("Intercepting Destination Link...");
        tvStatusTitle.setTextColor(0xFFF1F5F9);
        tvStatusTitle.setTextSize(18f);
        tvStatusTitle.setTypeface(Typeface.DEFAULT_BOLD);
        tvStatusTitle.setGravity(Gravity.CENTER);
        mainCard.addView(tvStatusTitle);

        // Verdict
        tvVerdict = new TextView(this);
        tvVerdict.setText("Auditing link against Threat Intelligence & AI Shield");
        tvVerdict.setTextColor(0xFF00F0FF);
        tvVerdict.setTextSize(13f);
        tvVerdict.setGravity(Gravity.CENTER);
        tvVerdict.setPadding(0, 6, 0, 20);
        mainCard.addView(tvVerdict);

        // URL Display Box
        tvUrlDisplay = new TextView(this);
        tvUrlDisplay.setText(targetUrl);
        tvUrlDisplay.setTextColor(0xFF94A3B8);
        tvUrlDisplay.setTextSize(12f);
        tvUrlDisplay.setTypeface(Typeface.MONOSPACE);
        tvUrlDisplay.setPadding(20, 16, 20, 16);
        tvUrlDisplay.setGravity(Gravity.CENTER);

        GradientDrawable urlBg = new GradientDrawable();
        urlBg.setColor(0xFF0A0C12);
        urlBg.setCornerRadius(12f);
        urlBg.setStroke(1, 0xFF2A2E3D);
        tvUrlDisplay.setBackground(urlBg);
        mainCard.addView(tvUrlDisplay);

        // Progress spinner
        scanProgress = new ProgressBar(this);
        scanProgress.setPadding(0, 24, 0, 12);
        mainCard.addView(scanProgress);

        tvScanNote = new TextView(this);
        tvScanNote.setText("Scanning domain trust, phishing patterns, & redirect risks...");
        tvScanNote.setTextColor(0xFF64748B);
        tvScanNote.setTextSize(11f);
        tvScanNote.setGravity(Gravity.CENTER);
        mainCard.addView(tvScanNote);

        // Reasons Container
        reasonsContainer = new LinearLayout(this);
        reasonsContainer.setOrientation(LinearLayout.VERTICAL);
        reasonsContainer.setPadding(0, 16, 0, 16);
        mainCard.addView(reasonsContainer);

        // Actions Container
        actionsContainer = new LinearLayout(this);
        actionsContainer.setOrientation(LinearLayout.VERTICAL);
        actionsContainer.setGravity(Gravity.CENTER);
        actionsContainer.setPadding(0, 16, 0, 0);
        mainCard.addView(actionsContainer);

        contentLayout.addView(mainCard);
        scrollView.addView(contentLayout);
        rootLayout.addView(scrollView);

        setContentView(rootLayout);
    }

    private void inspectUrl() {
        // Fast local pre-check heuristic
        final LocalEvaluation localResult = evaluateLocally(targetUrl);

        // If local heuristics detect definite phishing / high risk, show alert immediately!
        if ("RED".equals(localResult.riskLevel)) {
            renderRedBlockedUi(localResult.verdict, localResult.reasons);
        }

        // Call backend API for deep AI inspection and live audit logging
        VeristasApiClient.checkLink(targetUrl, sourceApp, new VeristasApiClient.Callback() {
            @Override
            public void onSuccess(JSONObject response) {
                if (isFinishing()) return;
                evaluationFinished = true;

                JSONObject result = response.optJSONObject("result");
                String risk = "GREEN";
                String verdict = "Verified Safe";
                List<String> reasons = new ArrayList<String>();

                if (result != null) {
                    risk = result.optString("risk_level", "GREEN").toUpperCase();
                    verdict = result.optString("verdict", "Safe to visit");
                    JSONArray reasonsArr = result.optJSONArray("reasons");
                    if (reasonsArr != null) {
                        for (int i = 0; i < reasonsArr.length(); i++) {
                            reasons.add(reasonsArr.optString(i));
                        }
                    }
                }

                if (reasons.isEmpty()) {
                    reasons = localResult.reasons;
                }

                handleFinalVerdict(risk, verdict, reasons);
            }

            @Override
            public void onError(String error) {
                if (isFinishing()) return;
                evaluationFinished = true;
                Log.w(TAG, "Backend check offline/failed, falling back to local heuristic: " + error);
                handleFinalVerdict(localResult.riskLevel, localResult.verdict, localResult.reasons);
            }
        });

        // 3.5 Second Safety Timeout: don't leave user hanging if network is offline
        mainHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!evaluationFinished && !isFinishing()) {
                    handleFinalVerdict(localResult.riskLevel, localResult.verdict, localResult.reasons);
                }
            }
        }, 3500);
    }

    private void handleFinalVerdict(String risk, String verdict, List<String> reasons) {
        scanProgress.setVisibility(View.GONE);
        tvScanNote.setVisibility(View.GONE);

        if ("RED".equals(risk)) {
            renderRedBlockedUi(verdict, reasons);
        } else if ("YELLOW".equals(risk)) {
            renderYellowCautionUi(verdict, reasons);
        } else {
            renderGreenSafeUi(verdict);
        }
    }

    /**
     * RED: CRITICAL PHISHING / SCAM / MALICIOUS LINK
     * STRICTLY PREVENTS THE MOBILE BROWSER FROM OPENING!
     */
    private void renderRedBlockedUi(String verdict, List<String> reasons) {
        // Warning vibration
        triggerWarningVibration();

        // Card Styling: Crimson Red Threat Glow
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(0xFF180A0D);
        cardBg.setCornerRadius(24f);
        cardBg.setStroke(3, 0xFFEF4444);
        mainCard.setBackground(cardBg);

        tvStatusIcon.setText("🚨");
        tvStatusTitle.setText("MALICIOUS LINK BLOCKED!");
        tvStatusTitle.setTextColor(0xFFEF4444);

        tvVerdict.setText("Threat: " + verdict);
        tvVerdict.setTextColor(0xFFFCA5A5);

        // Highlight bad URL with red alert box
        GradientDrawable urlBg = new GradientDrawable();
        urlBg.setColor(0xFF260D12);
        urlBg.setCornerRadius(12f);
        urlBg.setStroke(1, 0xFFEF4444);
        tvUrlDisplay.setBackground(urlBg);
        tvUrlDisplay.setTextColor(0xFFF87171);

        // Clear and show threat reasons
        reasonsContainer.removeAllViews();
        TextView tvReasonsHeader = new TextView(this);
        tvReasonsHeader.setText("Detected Security Threats:");
        tvReasonsHeader.setTextColor(0xFFEF4444);
        tvReasonsHeader.setTextSize(13f);
        tvReasonsHeader.setTypeface(Typeface.DEFAULT_BOLD);
        tvReasonsHeader.setPadding(0, 12, 0, 8);
        reasonsContainer.addView(tvReasonsHeader);

        for (String r : reasons) {
            TextView rView = new TextView(this);
            rView.setText("🛑 " + r);
            rView.setTextColor(0xFFFCA5A5);
            rView.setTextSize(12f);
            rView.setPadding(0, 4, 0, 4);
            reasonsContainer.addView(rView);
        }

        TextView tvWarningMsg = new TextView(this);
        tvWarningMsg.setText("VeristasOS has stopped this link from opening. Visiting this site could result in NetBanking password theft, UPI fraud, or malicious APK downloads.");
        tvWarningMsg.setTextColor(0xFF94A3B8);
        tvWarningMsg.setTextSize(12f);
        tvWarningMsg.setGravity(Gravity.CENTER);
        tvWarningMsg.setPadding(0, 12, 0, 12);
        reasonsContainer.addView(tvWarningMsg);

        // Action Buttons: Primary is ABORT & STAY SAFE
        actionsContainer.removeAllViews();

        Button btnClose = new Button(this);
        btnClose.setText("🛡️ Close & Return to Safety");
        btnClose.setTextColor(0xFFFFFFFF);
        btnClose.setTypeface(Typeface.DEFAULT_BOLD);
        btnClose.setTextSize(15f);
        btnClose.setPadding(24, 20, 24, 20);

        GradientDrawable btnBg = new GradientDrawable();
        btnBg.setColor(0xFFEF4444);
        btnBg.setCornerRadius(14f);
        btnClose.setBackground(btnBg);

        btnClose.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Toast.makeText(LinkInterceptionActivity.this, "Threat avoided safely", Toast.LENGTH_SHORT).show();
                finish();
            }
        });
        actionsContainer.addView(btnClose);

        // Secondary small bypass button (with strict double confirmation for security testers)
        TextView tvBypass = new TextView(this);
        tvBypass.setText("Advanced: Open anyway (Dangerous)");
        tvBypass.setTextColor(0xFF64748B);
        tvBypass.setTextSize(11f);
        tvBypass.setGravity(Gravity.CENTER);
        tvBypass.setPadding(0, 16, 0, 0);
        tvBypass.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                showDangerousBypassDialog();
            }
        });
        actionsContainer.addView(tvBypass);
    }

    /**
     * YELLOW: CAUTION / SUSPICIOUS / SHORTENED URL
     */
    private void renderYellowCautionUi(String verdict, List<String> reasons) {
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(0xFF18150A);
        cardBg.setCornerRadius(24f);
        cardBg.setStroke(3, 0xFFF59E0B);
        mainCard.setBackground(cardBg);

        tvStatusIcon.setText("⚠️");
        tvStatusTitle.setText("CAUTION: SUSPICIOUS LINK");
        tvStatusTitle.setTextColor(0xFFF59E0B);

        tvVerdict.setText("Notice: " + verdict);
        tvVerdict.setTextColor(0xFFFDE68A);

        reasonsContainer.removeAllViews();
        for (String r : reasons) {
            TextView rView = new TextView(this);
            rView.setText("⚠️ " + r);
            rView.setTextColor(0xFFFDE68A);
            rView.setTextSize(12f);
            rView.setPadding(0, 4, 0, 4);
            reasonsContainer.addView(rView);
        }

        actionsContainer.removeAllViews();

        Button btnBack = new Button(this);
        btnBack.setText("🛡️ Back to Safety (Recommended)");
        btnBack.setTextColor(0xFF0F1015);
        btnBack.setTypeface(Typeface.DEFAULT_BOLD);
        btnBack.setTextSize(14f);
        btnBack.setPadding(20, 16, 20, 16);

        GradientDrawable btnSafeBg = new GradientDrawable();
        btnSafeBg.setColor(0xFFF59E0B);
        btnSafeBg.setCornerRadius(12f);
        btnBack.setBackground(btnSafeBg);
        btnBack.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                finish();
            }
        });
        actionsContainer.addView(btnBack);

        Button btnProceed = new Button(this);
        btnProceed.setText("Open in Browser");
        btnProceed.setTextColor(0xFF94A3B8);
        btnProceed.setTextSize(12f);
        btnProceed.setBackgroundColor(Color.TRANSPARENT);
        btnProceed.setPadding(0, 12, 0, 0);
        btnProceed.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                launchActualBrowser(targetUrl);
            }
        });
        actionsContainer.addView(btnProceed);
    }

    /**
     * GREEN: SAFE & VERIFIED DESTINATION
     * Seamlessly launches actual browser without loop!
     */
    private void renderGreenSafeUi(String verdict) {
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(0xFF0A1812);
        cardBg.setCornerRadius(24f);
        cardBg.setStroke(3, 0xFF10B981);
        mainCard.setBackground(cardBg);

        tvStatusIcon.setText("✅");
        tvStatusTitle.setText("LINK VERIFIED & SAFE");
        tvStatusTitle.setTextColor(0xFF10B981);

        tvVerdict.setText("Opening in your browser...");
        tvVerdict.setTextColor(0xFFA7F3D0);

        actionsContainer.removeAllViews();

        Button btnOpenNow = new Button(this);
        btnOpenNow.setText("⚡ Open in Browser Now");
        btnOpenNow.setTextColor(0xFF0F1015);
        btnOpenNow.setTypeface(Typeface.DEFAULT_BOLD);
        btnOpenNow.setTextSize(14f);
        btnOpenNow.setPadding(20, 16, 20, 16);
        GradientDrawable btnSafeBg = new GradientDrawable();
        btnSafeBg.setColor(0xFF10B981);
        btnSafeBg.setCornerRadius(12f);
        btnOpenNow.setBackground(btnSafeBg);
        btnOpenNow.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                launchActualBrowser(targetUrl);
            }
        });
        actionsContainer.addView(btnOpenNow);

        mainHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!isFinishing()) {
                    launchActualBrowser(targetUrl);
                }
            }
        }, 800);
    }

    /**
     * Launches the user's actual browser (Chrome, Samsung Internet, etc.)
     * strictly excluding VeristasOS to prevent infinite launch loop!
     */
    private void launchActualBrowser(String url) {
        try {
            Intent browserIntent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            browserIntent.addCategory(Intent.CATEGORY_BROWSABLE);
            PackageManager pm = getPackageManager();
            List<ResolveInfo> activities = pm.queryIntentActivities(browserIntent, PackageManager.MATCH_DEFAULT_ONLY);

            String myPackage = getPackageName();
            String targetPackage = null;

            // Preferred browsers
            for (ResolveInfo info : activities) {
                String pkg = info.activityInfo.packageName;
                if (!pkg.equals(myPackage)) {
                    String pLower = pkg.toLowerCase();
                    if (pLower.contains("chrome") || pLower.contains("samsung") || pLower.contains("browser") ||
                        pLower.contains("firefox") || pLower.contains("brave") || pLower.contains("opera") || pLower.contains("edge")) {
                        targetPackage = pkg;
                        break;
                    }
                }
            }

            // Fallback: any browser that is not VeristasOS
            if (targetPackage == null) {
                for (ResolveInfo info : activities) {
                    String pkg = info.activityInfo.packageName;
                    if (!pkg.equals(myPackage)) {
                        targetPackage = pkg;
                        break;
                    }
                }
            }

            if (targetPackage != null) {
                browserIntent.setPackage(targetPackage);
                browserIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(browserIntent);
            } else {
                Intent chooser = Intent.createChooser(browserIntent, "Open Link with");
                chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(chooser);
            }
        } catch (Exception e) {
            Log.e(TAG, "Failed to launch browser", e);
            Toast.makeText(this, "Could not open browser: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        } finally {
            finish();
        }
    }

    private void showDangerousBypassDialog() {
        new AlertDialog.Builder(this)
            .setTitle("⚠️ Warning: High Security Risk")
            .setMessage("VeristasOS detected malicious phishing signatures on this destination. Opening this link may compromise your passwords or UPI security.\n\nAre you sure you want to proceed?")
            .setPositiveButton("Proceed (Dangerous)", new DialogInterface.OnClickListener() {
                @Override
                public void onClick(DialogInterface dialog, int which) {
                    launchActualBrowser(targetUrl);
                }
            })
            .setNegativeButton("Cancel & Stay Safe", null)
            .show();
    }

    private void triggerWarningVibration() {
        try {
            Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) {
                long[] pattern = {0, 200, 100, 200, 100, 300};
                v.vibrate(pattern, -1);
            }
        } catch (Exception ignored) {}
    }

    /**
     * Fast local heuristic fallback engine
     */
    private static class LocalEvaluation {
        String riskLevel;
        String verdict;
        List<String> reasons;

        LocalEvaluation(String riskLevel, String verdict, List<String> reasons) {
            this.riskLevel = riskLevel;
            this.verdict = verdict;
            this.reasons = reasons;
        }
    }

    private LocalEvaluation evaluateLocally(String url) {
        String host = "";
        String path = "";
        try {
            URI uri = new URI(url);
            host = uri.getHost() != null ? uri.getHost().toLowerCase() : "";
            path = uri.getPath() != null ? uri.getPath().toLowerCase() : "";
        } catch (Exception e) {
            host = url.toLowerCase();
        }

        List<String> reasons = new ArrayList<String>();

        // 1. Raw IP Host check
        Pattern ipPattern = Pattern.compile("^(\\d{1,3}\\.){3}\\d{1,3}$");
        if (ipPattern.matcher(host).matches()) {
            reasons.add("Raw IP address used instead of legitimate domain name.");
            return new LocalEvaluation("RED", "Dangerous: Direct IP Link", reasons);
        }

        // 2. Trusted Domain Fast-Path
        for (String td : LOCAL_TRUSTED_DOMAINS) {
            if (host.equals(td) || host.endsWith("." + td)) {
                reasons.add("Recognized verified destination (" + td + ").");
                return new LocalEvaluation("GREEN", "Safe / Verified Destination", reasons);
            }
        }

        // 3. Scam / Phishing Keywords Check
        String combined = (host + " " + path).toLowerCase();
        for (String kw : LOCAL_SCAM_KEYWORDS) {
            if (combined.contains(kw)) {
                reasons.add("Contains high-risk fraud trigger term '" + kw + "'.");
                return new LocalEvaluation("RED", "Blocked: Known Phishing Pattern", reasons);
            }
        }

        // 4. Typosquatting / Brand Impersonation Check
        String[] brands = {"sbi", "hdfc", "icici", "paytm", "phonepe", "amazon", "netflix"};
        for (String b : brands) {
            if (host.contains(b)) {
                reasons.add("Brand name detected on unverified domain (Brand Impersonation).");
                return new LocalEvaluation("RED", "Critical: Fake Brand Domain", reasons);
            }
        }

        // 5. High-Risk TLDs
        for (String tld : LOCAL_HIGH_RISK_TLDS) {
            if (host.endsWith(tld)) {
                reasons.add("Registered on high-risk throwaway domain '" + tld + "'.");
                return new LocalEvaluation("YELLOW", "Caution: High-Risk TLD", reasons);
            }
        }

        // 6. Shorteners
        String[] shorteners = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd", "rb.gy"};
        for (String s : shorteners) {
            if (host.equals(s) || host.endsWith("." + s)) {
                reasons.add("Shortened URL obscures final destination.");
                return new LocalEvaluation("YELLOW", "Caution: Shortened URL", reasons);
            }
        }

        reasons.add("No known threat signatures detected.");
        return new LocalEvaluation("GREEN", "Safe to visit", reasons);
    }
}
