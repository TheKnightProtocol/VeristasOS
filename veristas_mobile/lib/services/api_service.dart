import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../models/security_models.dart';

class ApiService {
  // Configurable base URL:
  // For iOS Simulator / macOS / Web -> http://127.0.0.1:8000
  // For Android Emulator -> http://10.0.2.2:8000
  static String baseUrl = defaultTargetPlatform == TargetPlatform.android
      ? 'http://10.0.2.2:8000'
      : 'http://127.0.0.1:8000';

  static final http.Client _client = http.Client();

  /// Fetches the live mobile telemetry dashboard summary
  static Future<DashboardSummary?> getDashboardSummary() async {
    try {
      final res = await _client.get(
        Uri.parse('$baseUrl/api/device/dashboard_summary'),
        headers: {'Accept': 'application/json'},
      ).timeout(const Duration(seconds: 8));

      if (res.statusCode == 200) {
        final data = jsonDecode(utf8.decode(res.bodyBytes));
        return DashboardSummary.fromJson(data);
      }
    } catch (e) {
      debugPrint('Error fetching dashboard summary: $e');
    }
    return null;
  }

  /// Evaluates a clicked URL with Universal Link Shield
  static Future<Map<String, dynamic>?> checkLink({
    required String url,
    required String sourceApp,
  }) async {
    try {
      final res = await _client.post(
        Uri.parse('$baseUrl/api/device/check_link'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'url': url,
          'source_app': sourceApp,
          'user_name': 'Mobile User',
        }),
      ).timeout(const Duration(seconds: 10));

      if (res.statusCode == 200) {
        return jsonDecode(utf8.decode(res.bodyBytes));
      }
    } catch (e) {
      debugPrint('Error checking link: $e');
    }
    return null;
  }

  /// Analyzes an incoming SMS or chat message in real-time
  static Future<Map<String, dynamic>?> analyzeMessage({
    required String sender,
    required String body,
    required String app,
  }) async {
    try {
      final res = await _client.post(
        Uri.parse('$baseUrl/api/device/analyze_message'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'sender': sender,
          'body': body,
          'app': app,
        }),
      ).timeout(const Duration(seconds: 10));

      if (res.statusCode == 200) {
        return jsonDecode(utf8.decode(res.bodyBytes));
      }
    } catch (e) {
      debugPrint('Error analyzing message: $e');
    }
    return null;
  }

  /// Sends a message to the AI Saathi assistant
  static Future<String?> sendChatMessage(String message) async {
    try {
      final res = await _client.post(
        Uri.parse('$baseUrl/api/chat'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'message': message,
          'session_id': 'flutter_mobile_session',
        }),
      ).timeout(const Duration(seconds: 15));

      if (res.statusCode == 200) {
        final data = jsonDecode(utf8.decode(res.bodyBytes));
        return data['reply'] ?? data['response'] ?? 'Response received.';
      }
    } catch (e) {
      debugPrint('Error chatting with AI Saathi: $e');
    }
    return null;
  }

  /// Fetches DeepShield Deepfake engine status
  static Future<Map<String, dynamic>?> getDeepfakeStatus() async {
    try {
      final res = await _client.get(
        Uri.parse('$baseUrl/api/deepfake/status'),
        headers: {'Accept': 'application/json'},
      ).timeout(const Duration(seconds: 8));
      if (res.statusCode == 200) {
        return jsonDecode(utf8.decode(res.bodyBytes));
      }
    } catch (e) {
      debugPrint('Error fetching deepfake status: $e');
    }
    return null;
  }

  /// Runs DeepShield demo image ('real' or 'fake') with Grad-CAM
  static Future<Map<String, dynamic>?> runDeepfakeDemoImage(
    String sampleType, {
    bool gradcam = true,
  }) async {
    try {
      final res = await _client.post(
        Uri.parse('$baseUrl/api/deepfake/demo/$sampleType?gradcam=$gradcam'),
        headers: {'Accept': 'application/json'},
      ).timeout(const Duration(seconds: 30));
      if (res.statusCode == 200) {
        return jsonDecode(utf8.decode(res.bodyBytes));
      }
    } catch (e) {
      debugPrint('Error running deepfake demo image: $e');
    }
    return null;
  }

  /// Runs DeepShield 8-frame demo video analysis
  static Future<Map<String, dynamic>?> runDeepfakeDemoVideo({
    int numFrames = 8,
    bool gradcam = true,
  }) async {
    try {
      final res = await _client.post(
        Uri.parse('$baseUrl/api/deepfake/demo-video?num_frames=$numFrames&gradcam=$gradcam'),
        headers: {'Accept': 'application/json'},
      ).timeout(const Duration(seconds: 60));
      if (res.statusCode == 200) {
        return jsonDecode(utf8.decode(res.bodyBytes));
      }
    } catch (e) {
      debugPrint('Error running deepfake demo video: $e');
    }
    return null;
  }
}
