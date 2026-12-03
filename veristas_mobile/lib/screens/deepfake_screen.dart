import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';

class DeepfakeScreen extends StatefulWidget {
  const DeepfakeScreen({super.key});

  @override
  State<DeepfakeScreen> createState() => _DeepfakeScreenState();
}

class _DeepfakeScreenState extends State<DeepfakeScreen> {
  Map<String, dynamic>? _status;
  Map<String, dynamic>? _result;
  bool _loading = false;
  bool _gradcam = true;

  @override
  void initState() {
    super.initState();
    _loadStatus();
  }

  Future<void> _loadStatus() async {
    final s = await ApiService.getDeepfakeStatus();
    if (mounted) setState(() => _status = s);
  }

  Future<void> _runDemo(String sampleType) async {
    setState(() => _loading = true);
    final res = await ApiService.runDeepfakeDemoImage(sampleType, gradcam: _gradcam);
    if (mounted) {
      setState(() {
        _result = res;
        _loading = false;
      });
    }
  }

  Future<void> _runDemoVideo() async {
    setState(() => _loading = true);
    final res = await ApiService.runDeepfakeDemoVideo(numFrames: 8, gradcam: _gradcam);
    if (mounted) {
      setState(() {
        _result = res;
        _loading = false;
      });
    }
  }

  Uint8List? _decodeB64Uri(String? dataUri) {
    if (dataUri == null || !dataUri.contains(',')) return null;
    try {
      return base64Decode(dataUri.split(',').last);
    } catch (_) {
      return null;
    }
  }

  @override
  Widget build(BuildContext context) {
    final weightsReady = _status?['weights_present'] == true;
    final modelName = _status?['model_name'] ?? 'DeepShield EfficientNet-B0';

    return Scaffold(
      appBar: AppBar(
        title: const Text('Deepfake Shield'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh, color: AppTheme.accentCyan),
            onPressed: _loadStatus,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppTheme.bgCard,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppTheme.borderColor),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  modelName,
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 15,
                    color: AppTheme.accentCyan,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  weightsReady
                      ? 'Neural Engine Ready · EfficientNet-B0 + Grad-CAM + 2D FFT'
                      : 'Forensic + 2D FFT Mode (connect backend with weights for neural mode)',
                  style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 10),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Grad-CAM Heatmap Overlay', style: TextStyle(fontSize: 13)),
                  value: _gradcam,
                  activeColor: AppTheme.accentCyan,
                  onChanged: (v) => setState(() => _gradcam = v),
                ),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    ElevatedButton(
                      onPressed: _loading ? null : () => _runDemo('real'),
                      child: const Text('Demo Real'),
                    ),
                    ElevatedButton(
                      onPressed: _loading ? null : () => _runDemo('fake'),
                      child: const Text('Demo Fake'),
                    ),
                    OutlinedButton(
                      onPressed: _loading ? null : _runDemoVideo,
                      child: const Text('Demo Video (8f)'),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          if (_loading)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: CircularProgressIndicator(color: AppTheme.accentCyan),
              ),
            )
          else if (_result != null)
            _buildResultCard(_result!),
        ],
      ),
    );
  }

  Widget _buildResultCard(Map<String, dynamic> r) {
    final label = (r['display_label'] ?? r['label'] ?? 'Unknown').toString();
    final probReal = ((r['prob_real'] ?? 0.0) as num).toDouble();
    final probFake = ((r['prob_fake'] ?? 0.0) as num).toDouble();
    final overlayBytes = _decodeB64Uri(r['gradcam_overlay_b64'] as String?);
    final origBytes = _decodeB64Uri(r['original_preview_b64'] as String?);

    final color = label == 'Real'
        ? Colors.greenAccent
        : (label == 'Fake' ? Colors.redAccent : Colors.amberAccent);

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.bgCard,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withValues(alpha: 0.6)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Verdict: $label',
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: color),
          ),
          const SizedBox(height: 6),
          Text(
            'P(Real): ${(probReal * 100).toStringAsFixed(1)}% · P(Fake): ${(probFake * 100).toStringAsFixed(1)}%',
            style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
          ),
          if (r['explanation'] != null) ...[
            const SizedBox(height: 8),
            Text(r['explanation'].toString(), style: const TextStyle(fontSize: 12)),
          ],
          if (overlayBytes != null) ...[
            const SizedBox(height: 12),
            const Text('Grad-CAM Suspicious Regions:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
            const SizedBox(height: 6),
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: Image.memory(overlayBytes, fit: BoxFit.contain),
            ),
          ] else if (origBytes != null) ...[
            const SizedBox(height: 12),
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: Image.memory(origBytes, fit: BoxFit.contain),
            ),
          ],
        ],
      ),
    );
  }
}
