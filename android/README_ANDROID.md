# 📱 VeristasOS Mobile Security Companion (Android)

Companion native Android service package for **VeristasOS — Your AI Saathi**.

This app hooks directly into the Android OS subsystems to provide 24/7 background security:
1. **SMS & Message Scanner**: Intercepts incoming SMS (`Telephony.Sms.Intents.SMS_RECEIVED`), syncs with VeristasOS backend, and alerts when phishing or banking scams are detected.
2. **Universal Link Shield**: Background `AccessibilityService` that inspects links clicked in **WhatsApp, Telegram, Chrome, and SMS** before opening, showing immediate **Red (Threat) / Yellow (Caution) / Green (Safe)** verdicts.
3. **Outer-Source Download Guard**: `BroadcastReceiver` on `DownloadManager.ACTION_DOWNLOAD_COMPLETE` that intercepts files and APKs downloaded outside the Google Play Store, checks for intrusive permissions, and issues clearance or blocking warnings.

---

## 🚀 How to Run in Android Studio

1. **Open Project**:
   - Open Android Studio.
   - Click **File > Open** and select the `/Users/hexahealth/Desktop/VeristasOS/android` directory.
2. **Sync Gradle**:
   - Android Studio will automatically sync gradle dependencies.
3. **Configure Backend IP**:
   - If using the **Android Emulator**, the default URL `http://10.0.2.2:8000` already points to your local FastAPI server.
   - If using a **Physical Android Device** connected via USB or Wi-Fi, set the IP in `MainActivity` to your computer's local Wi-Fi IP (e.g. `http://192.168.1.15:8000`).
4. **Run on Device**:
   - Click the green **Run (▶)** button in Android Studio.
5. **Grant Permissions**:
   - Tap **"Grant SMS & Message Scanner Permission"** to allow reading incoming SMS.
   - Tap **"Enable Universal Link Shield"** to activate the Accessibility Service in your phone's Settings.

---

## 📡 API Endpoints Hooked by Companion App

- `POST /api/device/sync_messages`: Ingests and evaluates incoming device SMS.
- `POST /api/device/check_link`: Evaluates links clicked across any Android app.
- `POST /api/device/inspect_download`: Inspects APK sideloads and outer-source downloads.
