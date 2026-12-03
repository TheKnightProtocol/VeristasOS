import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';

class PermissionsScreen extends StatefulWidget {
  const PermissionsScreen({super.key});

  @override
  State<PermissionsScreen> createState() => _PermissionsScreenState();
}

class _PermissionsScreenState extends State<PermissionsScreen> {
  final TextEditingController _urlController = TextEditingController(text: ApiService.baseUrl);
  String _emailPolicy = 'ALWAYS_ALLOW';
  String _calendarPolicy = 'ASK_FIRST';

  void _saveBaseUrl() {
    setState(() {
      ApiService.baseUrl = _urlController.text.trim();
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('✓ Server base URL updated to: ${ApiService.baseUrl}'),
        backgroundColor: AppTheme.accentGreen,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('⚙️ Policies & Settings'),
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        children: [
          // SERVER CONFIGURATION CARD
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.bgCard,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppTheme.borderColor),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  '🌐 Backend Server URL',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  'Set the VeristasOS FastAPI backend endpoint URL.',
                  style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _urlController,
                        style: const TextStyle(fontSize: 13, color: AppTheme.textPrimary),
                        decoration: InputDecoration(
                          hintText: 'http://127.0.0.1:8000',
                          filled: true,
                          fillColor: AppTheme.bgInput,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(8),
                            borderSide: const BorderSide(color: AppTheme.borderColor),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton(
                      onPressed: _saveBaseUrl,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.accentCyan,
                        foregroundColor: Colors.black,
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(8),
                        ),
                      ),
                      child: const Text('Save', style: TextStyle(fontWeight: FontWeight.w700)),
                    ),
                  ],
                ),
              ],
            ),
          ),
          // ANDROID SECURITY SERVICES SETUP (ONBOARDING & HARDENING)
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.bgCard,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppTheme.accentCyan.withValues(alpha: 0.3)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      '📱 Android System 1 Guard',
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.accentCyan,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: AppTheme.accentGreen.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: const Text(
                        '● LAYA ACTIVE (MPS)',
                        style: TextStyle(
                          color: AppTheme.accentGreen,
                          fontSize: 10,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                const Text(
                  'Configure real-time Android OS background listeners for SMS and Link protection.',
                  style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 12),
                _buildSystemGuardItem(
                  title: 'SMS Threat Scanner (RECEIVE_SMS)',
                  desc: 'Auto-inspects incoming bank, KYC, and power cut SMS with Laya in <1ms.',
                  status: 'Active (DLT Whitelist)',
                  color: AppTheme.accentGreen,
                ),
                const Divider(color: AppTheme.borderColor),
                _buildSystemGuardItem(
                  title: 'WhatsApp & Browser Link Shield',
                  desc: 'Accessibility listener intercepts clicks to prevent phishing before page loads.',
                  status: 'Enabled (Accessibility)',
                  color: AppTheme.accentGreen,
                ),
                const Divider(color: AppTheme.borderColor),
                _buildSystemGuardItem(
                  title: 'Outer-Source APK Dropper Guard',
                  desc: 'Monitors Downloads folder for sideloaded Trojan APKs.',
                  status: 'Monitoring',
                  color: AppTheme.accentCyan,
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => _showAndroidSettingsHelp(context),
                  icon: const Icon(Icons.help_outline, size: 16, color: AppTheme.accentCyan),
                  label: const Text(
                    'Android 13/14 "Restricted Settings" Guide',
                    style: TextStyle(fontSize: 12, color: AppTheme.accentCyan, fontWeight: FontWeight.w600),
                  ),
                  style: OutlinedButton.styleFrom(
                    side: const BorderSide(color: AppTheme.accentCyan),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),

          // PERMISSION RULES CARD
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.bgCard,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppTheme.borderColor),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  '🛡️ Action Permission Rules',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 12),

                // RULE 1: EMAIL
                _buildRuleItem(
                  title: '📧 Email Actions',
                  sub: 'Summaries, meeting reminders, spam filter',
                  child: DropdownButton<String>(
                    value: _emailPolicy,
                    dropdownColor: AppTheme.bgCard,
                    underline: const SizedBox(),
                    style: const TextStyle(color: AppTheme.accentCyan, fontSize: 12, fontWeight: FontWeight.w700),
                    items: const [
                      DropdownMenuItem(value: 'ALWAYS_ALLOW', child: Text('ALWAYS_ALLOW (Auto-Act)')),
                      DropdownMenuItem(value: 'ASK_FIRST', child: Text('ASK_FIRST (Ask User)')),
                    ],
                    onChanged: (val) {
                      if (val != null) setState(() => _emailPolicy = val);
                    },
                  ),
                ),
                const Divider(color: AppTheme.borderColor),

                // RULE 2: FINANCIAL
                _buildRuleItem(
                  title: '💰 Financial & UPI',
                  sub: 'OTP, Bank PINs, Aadhaar/PAN upload',
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(
                      color: AppTheme.accentRose.withValues(alpha: 0.18),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Text(
                      'NEVER_ALLOW (Strictly Blocked)',
                      style: TextStyle(
                        color: AppTheme.accentRose,
                        fontWeight: FontWeight.w800,
                        fontSize: 11,
                      ),
                    ),
                  ),
                ),
                const Divider(color: AppTheme.borderColor),

                // RULE 3: CALENDAR
                _buildRuleItem(
                  title: '📅 Calendar & Meetings',
                  sub: 'Scheduling invitations & deadlines',
                  child: DropdownButton<String>(
                    value: _calendarPolicy,
                    dropdownColor: AppTheme.bgCard,
                    underline: const SizedBox(),
                    style: const TextStyle(color: AppTheme.accentCyan, fontSize: 12, fontWeight: FontWeight.w700),
                    items: const [
                      DropdownMenuItem(value: 'ASK_FIRST', child: Text('ASK_FIRST (Ask Before Adding)')),
                      DropdownMenuItem(value: 'ALWAYS_ALLOW', child: Text('ALWAYS_ALLOW (Auto-Add)')),
                    ],
                    onChanged: (val) {
                      if (val != null) setState(() => _calendarPolicy = val);
                    },
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // ABOUT VERISTASOS
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.bgCard,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppTheme.borderColor),
            ),
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'VeristasOS Mobile Companion v1.0',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                  ),
                ),
                SizedBox(height: 4),
                Text(
                  'Dual-Engine Digital Trust Architecture: System 1 (Fast Local Laya heuristics) + System 2 (Comprehensive Gemini Verification).',
                  style: TextStyle(fontSize: 12, color: AppTheme.textSecondary, height: 1.4),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSystemGuardItem({
    required String title,
    required String desc,
    required String status,
    required Color color,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 2),
                Text(
                  desc,
                  style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(
              status,
              style: TextStyle(color: color, fontSize: 10, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }

  void _showAndroidSettingsHelp(BuildContext context) {
    showModalBottomSheet(
      context: context,
      backgroundColor: AppTheme.bgCard,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return Padding(
          padding: const EdgeInsets.all(20),
          child: ListView(
            shrinkWrap: true,
            children: [
              const Text(
                '🔓 Enabling Background Guard on Android 13/14+',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w800,
                  color: AppTheme.accentCyan,
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Google flags Accessibility & SMS permissions for sideloaded apps under "Restricted Settings". Follow these simple 4 steps:',
                style: TextStyle(fontSize: 12.5, color: AppTheme.textSecondary, height: 1.4),
              ),
              const SizedBox(height: 14),
              _buildStepRow('1', 'Open Android Settings -> Apps -> VeristasOS Guard.'),
              _buildStepRow('2', 'Tap the 3-dots menu [⋮] at the top right corner.'),
              _buildStepRow('3', 'Tap "Allow restricted settings" and confirm with fingerprint/PIN.'),
              _buildStepRow('4', 'Now open Accessibility -> VeristasOS Link Shield -> Enable.'),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () => Navigator.pop(ctx),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.accentCyan,
                  foregroundColor: Colors.black,
                  padding: const EdgeInsets.symmetric(vertical: 12),
                ),
                child: const Text('Got it! (Dismiss)', style: TextStyle(fontWeight: FontWeight.w700)),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildStepRow(String stepNum, String text) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(
            radius: 11,
            backgroundColor: AppTheme.accentCyan.withValues(alpha: 0.2),
            child: Text(
              stepNum,
              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: AppTheme.accentCyan),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              text,
              style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary, height: 1.3),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRuleItem({
    required String title,
    required String sub,
    required Widget child,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textPrimary,
                ),
              ),
              child,
            ],
          ),
          const SizedBox(height: 2),
          Text(
            sub,
            style: const TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
          ),
        ],
      ),
    );
  }
}
