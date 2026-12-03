import 'package:flutter_test/flutter_test.dart';
import 'package:veristas_mobile/main.dart';

void main() {
  testWidgets('VeristasMobileApp smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const VeristasMobileApp());
    expect(find.text('VERISTASOS'), findsOneWidget);
  });
}
