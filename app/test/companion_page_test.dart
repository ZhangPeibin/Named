import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:named/features/companion/domain/companion_profile.dart';
import 'package:named/features/companion/presentation/companion_page.dart';
import 'package:named/features/companion/providers/companion_providers.dart';

import 'support/i18n_test_helpers.dart';

void main() {
  testWidgets('companion page shows the profile and opens editing', (
    tester,
  ) async {
    const profile = CompanionProfile(
      name: 'Pip',
      gender: CompanionGender.female,
      hobby: 'watching clouds',
      avatarKey: 'companion_chill',
      voiceKey: 'companion_default',
      setupDismissed: false,
    );

    await pumpWithTranslations(
      tester,
      child: ProviderScope(
        overrides: [companionProvider.overrideWith((ref) async => profile)],
        child: const CompanionPage(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('companion.page')), findsOneWidget);
    expect(find.text('Pip'), findsOneWidget);
    expect(find.text('watching clouds'), findsOneWidget);
    expect(find.byKey(const Key('companion.page.edit')), findsOneWidget);

    await tester.tap(find.byKey(const Key('companion.page.edit')));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('companion.nameInput')), findsOneWidget);
  });

  testWidgets('unnamed companion page offers naming', (tester) async {
    const profile = CompanionProfile(
      avatarKey: 'companion_chill',
      voiceKey: 'companion_default',
      setupDismissed: false,
    );

    await pumpWithTranslations(
      tester,
      child: ProviderScope(
        overrides: [companionProvider.overrideWith((ref) async => profile)],
        child: const CompanionPage(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('companion.page.name')), findsOneWidget);
    expect(find.byKey(const Key('companion.page.edit')), findsNothing);
  });
}
