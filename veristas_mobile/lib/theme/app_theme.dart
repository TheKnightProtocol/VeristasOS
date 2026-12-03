import 'package:flutter/material.dart';

class AppTheme {
  // Brand & Background Colors
  static const Color bgWorkspace = Color(0xFF121319);
  static const Color bgSidebar = Color(0xFF0A0B0E);
  static const Color bgCard = Color(0xFF1A1C24);
  static const Color bgSubtle = Color(0xFF161820);
  static const Color bgInput = Color(0xFF232632);
  static const Color bgHover = Color(0xFF2D3140);

  // Accents & Status Indicators
  static const Color accentCyan = Color(0xFF00F0FF);
  static const Color accentGreen = Color(0xFF10B981);
  static const Color accentAmber = Color(0xFFF59E0B);
  static const Color accentRose = Color(0xFFEF4444);
  static const Color accentViolet = Color(0xFFA855F7);

  // Text Colors
  static const Color textPrimary = Color(0xFFF8FAFC);
  static const Color textSecondary = Color(0xFF94A3B8);
  static const Color textMuted = Color(0xFF64748B);

  // Borders
  static const Color borderColor = Color(0x1AFFFFFF);

  // Dark Theme
  static ThemeData get darkTheme {
    return ThemeData(
      brightness: Brightness.dark,
      scaffoldBackgroundColor: bgWorkspace,
      primaryColor: accentCyan,
      cardColor: bgCard,
      colorScheme: const ColorScheme.dark(
        primary: accentCyan,
        secondary: accentViolet,
        surface: bgCard,
        error: accentRose,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: bgSidebar,
        elevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: textPrimary,
          fontSize: 17,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.3,
        ),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: bgSidebar,
        selectedItemColor: accentCyan,
        unselectedItemColor: textSecondary,
        type: BottomNavigationBarType.fixed,
        elevation: 12,
      ),
      fontFamily: 'Inter',
    );
  }
}
