class MessageItem {
  final int id;
  final String sender;
  final String body;
  final String securityStatus;
  final String threatCategory;
  final String analysisSummary;
  final List<String> reasons;
  final String app;
  final String timestamp;

  MessageItem({
    required this.id,
    required this.sender,
    required this.body,
    required this.securityStatus,
    required this.threatCategory,
    required this.analysisSummary,
    required this.reasons,
    required this.app,
    required this.timestamp,
  });

  factory MessageItem.fromJson(Map<String, dynamic> json) {
    return MessageItem(
      id: json['id'] ?? 0,
      sender: json['sender'] ?? '',
      body: json['body'] ?? '',
      securityStatus: json['security_status'] ?? 'UNKNOWN',
      threatCategory: json['threat_category'] ?? '',
      analysisSummary: json['analysis_summary'] ?? '',
      reasons: List<String>.from(json['reasons'] ?? []),
      app: json['app'] ?? 'SMS',
      timestamp: json['timestamp'] ?? '',
    );
  }

  bool get isThreat => securityStatus.toUpperCase() == 'INSECURE';
}

class LinkAuditItem {
  final int id;
  final String url;
  final String domain;
  final String sourceApp;
  final String riskLevel; // RED, YELLOW, GREEN
  final String verdict;
  final List<String> reasons;
  final String timestamp;

  LinkAuditItem({
    required this.id,
    required this.url,
    required this.domain,
    required this.sourceApp,
    required this.riskLevel,
    required this.verdict,
    required this.reasons,
    required this.timestamp,
  });

  factory LinkAuditItem.fromJson(Map<String, dynamic> json) {
    return LinkAuditItem(
      id: json['id'] ?? 0,
      url: json['url'] ?? '',
      domain: json['domain'] ?? '',
      sourceApp: json['source_app'] ?? '',
      riskLevel: json['risk_level'] ?? 'YELLOW',
      verdict: json['verdict'] ?? '',
      reasons: List<String>.from(json['reasons'] ?? []),
      timestamp: json['timestamp'] ?? '',
    );
  }
}

class DownloadItem {
  final int id;
  final String fileName;
  final String sourceUrl;
  final String sourceType;
  final String riskLevel;
  final String verdict;
  final String recommendation;
  final List<String> reasons;
  final List<String> permissionsFlagged;
  final bool isFreeToDownload;

  DownloadItem({
    required this.id,
    required this.fileName,
    required this.sourceUrl,
    required this.sourceType,
    required this.riskLevel,
    required this.verdict,
    required this.recommendation,
    required this.reasons,
    required this.permissionsFlagged,
    required this.isFreeToDownload,
  });

  factory DownloadItem.fromJson(Map<String, dynamic> json) {
    return DownloadItem(
      id: json['id'] ?? 0,
      fileName: json['file_name'] ?? '',
      sourceUrl: json['source_url'] ?? '',
      sourceType: json['source_type'] ?? 'OUTER_SOURCE',
      riskLevel: json['risk_level'] ?? 'CAUTION',
      verdict: json['verdict'] ?? '',
      recommendation: json['recommendation'] ?? '',
      reasons: List<String>.from(json['reasons'] ?? []),
      permissionsFlagged: List<String>.from(json['permissions_flagged'] ?? []),
      isFreeToDownload: json['is_free_to_download'] ?? false,
    );
  }
}

class DashboardSummary {
  final int totalMessages;
  final int threatMessages;
  final int safeMessages;
  final int totalLinks;
  final int redLinks;
  final int yellowLinks;
  final int greenLinks;
  final int totalDownloads;
  final int blockedDownloads;
  final int freeDownloads;
  final List<MessageItem> recentMessages;
  final List<LinkAuditItem> recentLinks;
  final List<DownloadItem> recentDownloads;

  DashboardSummary({
    required this.totalMessages,
    required this.threatMessages,
    required this.safeMessages,
    required this.totalLinks,
    required this.redLinks,
    required this.yellowLinks,
    required this.greenLinks,
    required this.totalDownloads,
    required this.blockedDownloads,
    required this.freeDownloads,
    required this.recentMessages,
    required this.recentLinks,
    required this.recentDownloads,
  });

  factory DashboardSummary.fromJson(Map<String, dynamic> json) {
    final msgStats = json['messages'] ?? {};
    final linkStats = json['links'] ?? {};
    final dlStats = json['downloads'] ?? {};

    return DashboardSummary(
      totalMessages: msgStats['total'] ?? 0,
      threatMessages: msgStats['insecure'] ?? 0,
      safeMessages: msgStats['secure'] ?? 0,
      totalLinks: linkStats['total'] ?? 0,
      redLinks: linkStats['red'] ?? 0,
      yellowLinks: linkStats['yellow'] ?? 0,
      greenLinks: linkStats['green'] ?? 0,
      totalDownloads: dlStats['total'] ?? 0,
      blockedDownloads: dlStats['blocked'] ?? 0,
      freeDownloads: dlStats['free'] ?? 0,
      recentMessages: (json['recent_messages'] as List? ?? [])
          .map((m) => MessageItem.fromJson(m))
          .toList(),
      recentLinks: (json['recent_links'] as List? ?? [])
          .map((l) => LinkAuditItem.fromJson(l))
          .toList(),
      recentDownloads: (json['recent_downloads'] as List? ?? [])
          .map((d) => DownloadItem.fromJson(d))
          .toList(),
    );
  }
}
