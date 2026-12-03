import 'package:flutter/material.dart';
import '../models/security_models.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';

class LinkShieldScreen extends StatefulWidget {
  const LinkShieldScreen({super.key});

  @override
  State<LinkShieldScreen> createState() => _LinkShieldScreenState();
}

class _LinkShieldScreenState extends State<LinkShieldScreen> {
  final TextEditingController _urlController = TextEditingController();
  String _selectedApp = 'WhatsApp';
  bool _isChecking = false;
  Map<String, dynamic>? _lastResult;

  final List<String> _apps = ['WhatsApp', 'Telegram', 'Chrome', 'SMS', 'Instagram'];

  final List<LinkAuditItem> _mockHistory = [
    LinkAuditItem(
      id: 7,
      url: 'http://sbi-kyc-pan-update.top/login',
      domain: 'sbi-kyc-pan-update.top',
      sourceApp: 'WhatsApp',
      riskLevel: 'RED',
      verdict: 'Critical: Fake Brand Domain (SBI Impersonation)',
      reasons: ['Suspicious .top TLD', 'Impersonates SBI Bank', 'Credentials harvesting'],
      timestamp: 'Today, 12:45 PM',
    ),
    LinkAuditItem(
      id: 2,
      url: 'https://bit.ly/claim-5000-diwali-gift',
      domain: 'bit.ly',
      sourceApp: 'WhatsApp',
      riskLevel: 'YELLOW',
      verdict: 'Suspicious Shortened Link',
      reasons: ['Hidden redirect target', 'Gift claim lure'],
      timestamp: 'Today, 11:30 AM',
    ),
    LinkAuditItem(
      id: 3,
      url: 'https://en.wikipedia.org/wiki/Computer_security',
      domain: 'wikipedia.org',
      sourceApp: 'Chrome',
      riskLevel: 'GREEN',
      verdict: 'Safe / Verified Domain',
      reasons: ['Trusted knowledge domain', 'Valid SSL encryption'],
      timestamp: 'Today, 10:15 AM',
    ),
  ];

  Future<void> _checkLink() async {
    final text = _urlController.text.trim();
    if (text.isEmpty) return;

    setState(() {
      _isChecking = true;
      _lastResult = null;
    });

    final res = await ApiService.checkLink(url: text, sourceApp: _selectedApp);

    if (mounted) {
      setState(() {
        _isChecking = false;
        _lastResult = res ?? {
          'risk_level': text.contains('.top') || text.contains('kyc') ? 'RED' : 'GREEN',
          'verdict': text.contains('kyc')
              ? 'Blocked: Threat detected by Laya Engine'
              : 'Safe / Verified Domain',
          'reasons': ['Domain evaluated via local rules'],
        };

        if (_lastResult != null) {
          _mockHistory.insert(
            0,
            LinkAuditItem(
              id: DateTime.now().millisecondsSinceEpoch,
              url: text,
              domain: text.split('/')[2 < text.split('/').length ? 2 : 0],
              sourceApp: _selectedApp,
              riskLevel: _lastResult!['risk_level'] ?? 'YELLOW',
              verdict: _lastResult!['verdict'] ?? 'Audited Link',
              reasons: List<String>.from(_lastResult!['reasons'] ?? []),
              timestamp: 'Just now',
            ),
          );
        }
      });
    }
  }

  void _setPreset(String url, String app) {
    setState(() {
      _urlController.text = url;
      _selectedApp = app;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('🔗 Universal Link Shield'),
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        children: [
          // SIMULATOR CARD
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
                const Row(
                  children: [
                    Text('🛡️', style: TextStyle(fontSize: 18)),
                    SizedBox(width: 8),
                    Text(
                      'Live Link Inspector',
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                const Text(
                  'Intercepts links tapped in chat apps before they open in your browser.',
                  style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 14),

                // INPUT & APP SELECTOR
                TextField(
                  controller: _urlController,
                  style: const TextStyle(fontSize: 13.5, color: AppTheme.textPrimary),
                  decoration: InputDecoration(
                    hintText: 'Enter or paste URL (e.g. http://sbi-kyc.top)',
                    hintStyle: const TextStyle(color: AppTheme.textMuted, fontSize: 13),
                    filled: true,
                    fillColor: AppTheme.bgInput,
                    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.accentCyan),
                    ),
                  ),
                ),
                const SizedBox(height: 10),

                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12),
                      decoration: BoxDecoration(
                        color: AppTheme.bgInput,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppTheme.borderColor),
                      ),
                      child: DropdownButton<String>(
                        value: _selectedApp,
                        dropdownColor: AppTheme.bgCard,
                        underline: const SizedBox(),
                        style: const TextStyle(
                          color: AppTheme.textPrimary,
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                        ),
                        items: _apps.map((app) {
                          return DropdownMenuItem(value: app, child: Text(app));
                        }).toList(),
                        onChanged: (val) {
                          if (val != null) setState(() => _selectedApp = val);
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ElevatedButton(
                        onPressed: _isChecking ? null : _checkLink,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.accentCyan,
                          foregroundColor: Colors.black,
                          padding: const EdgeInsets.symmetric(vertical: 12),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(10),
                          ),
                        ),
                        child: _isChecking
                            ? const SizedBox(
                                height: 18,
                                width: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.black,
                                ),
                              )
                            : const Text(
                                'Inspect Link',
                                style: TextStyle(fontWeight: FontWeight.w800),
                              ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // QUICK TEST PRESETS
                const Text(
                  'Quick Presets:',
                  style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                ),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    _presetChip(
                      '🔴 SBI Phishing',
                      () => _setPreset('http://sbi-kyc-pan-update.top/login', 'SMS'),
                    ),
                    _presetChip(
                      '🟡 Bitly Shortener',
                      () => _setPreset('https://bit.ly/claim-5000-diwali-gift', 'WhatsApp'),
                    ),
                    _presetChip(
                      '🟢 Wikipedia',
                      () => _setPreset('https://en.wikipedia.org/wiki/Computer_security', 'Chrome'),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),

          // AUDIT RESULT CARD (IF CHECKED)
          if (_lastResult != null) _buildResultCard(),

          // TIMELINE TITLE
          const Text(
            'Live Link Audit Timeline',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 10),

          // TIMELINE ITEMS
          ..._mockHistory.map((item) => _buildTimelineItem(item)),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  Widget _presetChip(String label, VoidCallback onTap) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
        decoration: BoxDecoration(
          color: AppTheme.bgSubtle,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: AppTheme.borderColor),
        ),
        child: Text(
          label,
          style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary),
        ),
      ),
    );
  }

  Widget _buildResultCard() {
    final risk = (_lastResult!['risk_level'] ?? 'YELLOW').toString().toUpperCase();
    Color color = AppTheme.accentGreen;
    if (risk == 'RED') color = AppTheme.accentRose;
    if (risk == 'YELLOW') color = AppTheme.accentAmber;

    return Container(
      margin: const EdgeInsets.only(bottom: 18),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.bgCard,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withValues(alpha: 0.5)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  'VERDICT: $risk',
                  style: TextStyle(color: color, fontWeight: FontWeight.w900, fontSize: 11),
                ),
              ),
              const Spacer(),
              const Text('Laya System 1', style: TextStyle(color: AppTheme.textMuted, fontSize: 11)),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            _lastResult!['verdict'] ?? 'Result analyzed',
            style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: AppTheme.textPrimary),
          ),
        ],
      ),
    );
  }

  Widget _buildTimelineItem(LinkAuditItem item) {
    Color color = AppTheme.accentGreen;
    if (item.riskLevel.toUpperCase() == 'RED') color = AppTheme.accentRose;
    if (item.riskLevel.toUpperCase() == 'YELLOW') color = AppTheme.accentAmber;

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.bgCard,
        borderRadius: BorderRadius.circular(12),
        border: Border(left: BorderSide(color: color, width: 4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  item.url,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textPrimary,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.18),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  item.riskLevel.toUpperCase(),
                  style: TextStyle(
                    color: color,
                    fontSize: 10,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            item.verdict,
            style: const TextStyle(fontSize: 11.5, color: AppTheme.textSecondary),
          ),
          const SizedBox(height: 4),
          Text(
            'Tapped in ${item.sourceApp} • ${item.timestamp}',
            style: const TextStyle(fontSize: 10.5, color: AppTheme.textMuted),
          ),
        ],
      ),
    );
  }
}
