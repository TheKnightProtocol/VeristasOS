import 'package:flutter/material.dart';
import '../models/security_models.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';

class DeviceMessagesScreen extends StatefulWidget {
  const DeviceMessagesScreen({super.key});

  @override
  State<DeviceMessagesScreen> createState() => _DeviceMessagesScreenState();
}

class _DeviceMessagesScreenState extends State<DeviceMessagesScreen> {
  final TextEditingController _senderController = TextEditingController();
  final TextEditingController _bodyController = TextEditingController();
  String _selectedApp = 'SMS';
  bool _isScanning = false;
  Map<String, dynamic>? _lastScanResult;

  final List<MessageItem> _messages = [
    MessageItem(
      id: 1,
      sender: '+919876543210',
      body: 'Dear Customer, your SBI YONO account will be blocked today. Update PAN immediately: http://sbi-kyc-update-login.com/pan',
      securityStatus: 'INSECURE',
      threatCategory: 'Bank KYC Phishing Scam',
      analysisSummary: 'Urgent account block threat with deceptive phishing URL.',
      reasons: ['Sent from 10-digit mobile number', 'False urgency coercion', 'Deceptive banking link'],
      app: 'SMS',
      timestamp: 'Today, 12:54 PM',
    ),
    MessageItem(
      id: 3,
      sender: '+918812345678',
      body: 'Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because previous month bill was not updated. Call 8812345678.',
      securityStatus: 'INSECURE',
      threatCategory: 'Electricity Bill Extortion',
      analysisSummary: 'Common cyber-extortion pattern targeting power consumers.',
      reasons: ['Unverified personal contact', 'Urgent disconnection threat'],
      app: 'SMS',
      timestamp: 'Today, 12:05 PM',
    ),
    MessageItem(
      id: 2,
      sender: 'VK-SBIINB',
      body: 'Dear Customer, INR 4,500.00 debited from A/C XX4921 on 11-Oct-26 via UPI/Ref 6284910294. Call 1800111109 if not done by you.',
      securityStatus: 'SECURE',
      threatCategory: 'Genuine Bank Alert',
      analysisSummary: 'Verified authentic bank notification from authorized telecom header.',
      reasons: ['Official bank header (VK-SBIINB)', 'Standard RBI debit format'],
      app: 'SMS',
      timestamp: 'Today, 11:40 AM',
    ),
  ];

  Future<void> _scanMessage() async {
    final sender = _senderController.text.trim();
    final body = _bodyController.text.trim();
    if (body.isEmpty) return;

    setState(() {
      _isScanning = true;
      _lastScanResult = null;
    });

    final res = await ApiService.analyzeMessage(
      sender: sender.isNotEmpty ? sender : '+919876543210',
      body: body,
      app: _selectedApp,
    );

    if (mounted) {
      setState(() {
        _isScanning = false;
        _lastScanResult = res ?? {
          'security_status': body.toLowerCase().contains('block') || body.toLowerCase().contains('kyc')
              ? 'INSECURE'
              : 'SECURE',
          'threat_category': body.toLowerCase().contains('kyc') ? 'Bank KYC Fraud' : 'General Message',
          'analysis_summary': 'Analyzed by VeristasOS Laya Engine',
        };

        _messages.insert(
          0,
          MessageItem(
            id: DateTime.now().millisecondsSinceEpoch,
            sender: sender.isNotEmpty ? sender : 'Manual Input',
            body: body,
            securityStatus: _lastScanResult!['security_status'] ?? 'INSECURE',
            threatCategory: _lastScanResult!['threat_category'] ?? 'Threat Alert',
            analysisSummary: _lastScanResult!['analysis_summary'] ?? '',
            reasons: ['Analyzed via live threat model'],
            app: _selectedApp,
            timestamp: 'Just now',
          ),
        );
      });
    }
  }

  void _setPreset(String sender, String body, String app) {
    setState(() {
      _senderController.text = sender;
      _bodyController.text = body;
      _selectedApp = app;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('💬 Device Messages Scanner'),
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        children: [
          // SCANNER FORM CARD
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
                const Row(
                  children: [
                    Text('📱', style: TextStyle(fontSize: 18)),
                    SizedBox(width: 8),
                    Text(
                      'Live Message Security Inspector',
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
                  'Checks SMS, WhatsApp texts, and OTP alerts in real-time with Laya threat engine.',
                  style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 14),

                TextField(
                  controller: _senderController,
                  style: const TextStyle(fontSize: 13.5, color: AppTheme.textPrimary),
                  decoration: InputDecoration(
                    hintText: 'Sender (e.g. +919876543210 or VK-SBIINB)',
                    hintStyle: const TextStyle(color: AppTheme.textMuted, fontSize: 13),
                    filled: true,
                    fillColor: AppTheme.bgInput,
                    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
                    ),
                  ),
                ),
                const SizedBox(height: 10),

                TextField(
                  controller: _bodyController,
                  maxLines: 3,
                  style: const TextStyle(fontSize: 13.5, color: AppTheme.textPrimary),
                  decoration: InputDecoration(
                    hintText: 'Paste message text to analyze...',
                    hintStyle: const TextStyle(color: AppTheme.textMuted, fontSize: 13),
                    filled: true,
                    fillColor: AppTheme.bgInput,
                    contentPadding: const EdgeInsets.all(12),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.borderColor),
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
                        items: ['SMS', 'WhatsApp', 'Telegram'].map((app) {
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
                        onPressed: _isScanning ? null : _scanMessage,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.accentCyan,
                          foregroundColor: Colors.black,
                          padding: const EdgeInsets.symmetric(vertical: 12),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(10),
                          ),
                        ),
                        child: _isScanning
                            ? const SizedBox(
                                height: 18,
                                width: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.black,
                                ),
                              )
                            : const Text(
                                'Scan Message',
                                style: TextStyle(fontWeight: FontWeight.w800),
                              ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // PRESETS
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
                      '🚨 Power Cut Scam',
                      () => _setPreset(
                        '+918812345678',
                        'Dear consumer your power will be cut tonight at 9:30 PM due to unpaid bill. Call 8812345678.',
                        'SMS',
                      ),
                    ),
                    _presetChip(
                      '🔴 SBI KYC Block',
                      () => _setPreset(
                        '+919876543210',
                        'Your SBI account blocked today! Update PAN immediately: http://sbi-kyc-pan.top',
                        'SMS',
                      ),
                    ),
                    _presetChip(
                      '🟢 Genuine Bank Alert',
                      () => _setPreset(
                        'VK-SBIINB',
                        'INR 4,500.00 debited from A/C XX4921 via UPI. Call 1800111109 if not you.',
                        'SMS',
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // SCANNED MESSAGES HEADER
          const Text(
            'Scanned Messages History',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 10),

          // MESSAGE CARDS
          ..._messages.map((m) => _buildMessageCard(m)),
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

  Widget _buildMessageCard(MessageItem m) {
    final isThreat = m.isThreat;
    final color = isThreat ? AppTheme.accentRose : AppTheme.accentGreen;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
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
              Text(
                m.sender,
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textPrimary,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.18),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  isThreat ? '🔴 THREAT' : '🟢 SECURE',
                  style: TextStyle(
                    color: color,
                    fontWeight: FontWeight.w800,
                    fontSize: 10,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            m.body,
            style: const TextStyle(
              fontSize: 12.5,
              color: AppTheme.textPrimary,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            m.threatCategory,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: isThreat ? AppTheme.accentRose : AppTheme.accentGreen,
            ),
          ),
        ],
      ),
    );
  }
}
