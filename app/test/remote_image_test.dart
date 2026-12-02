import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:named/core/images/image_bytes_api.dart';
import 'package:named/core/images/image_providers.dart';
import 'package:named/core/images/remote_image.dart';

import 'support/i18n_test_helpers.dart';

final _png = Uint8List.fromList(
  base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=',
  ),
);

class _FakeImageBytesApi implements ImageBytesApi {
  @override
  Future<List<int>> fetch(String url) async {
    return _png;
  }
}

void main() {
  testWidgets('renders authenticated image bytes', (tester) async {
    await pumpWithTranslations(
      tester,
      child: ProviderScope(
        overrides: [
          imageBytesApiProvider.overrideWithValue(_FakeImageBytesApi()),
        ],
        child: const SizedBox(
          width: 40,
          height: 40,
          child: RemoteImage(url: '/api/v1/images/photo-scans/scan.jpg'),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byType(Image), findsOneWidget);
  });
}
