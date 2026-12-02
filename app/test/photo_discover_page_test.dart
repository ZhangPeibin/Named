import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:named/core/media/media_providers.dart';
import 'package:named/core/media/photo_picker.dart';
import 'package:named/features/discover/data/api/discover_api.dart';
import 'package:named/features/discover/data/api/photo_scan_api.dart';
import 'package:named/features/discover/data/dto/discover_dto.dart';
import 'package:named/features/discover/data/dto/photo_scan_dto.dart';
import 'package:named/features/discover/domain/discover.dart';
import 'package:named/features/discover/presentation/photo_discover_page.dart';
import 'package:named/features/discover/providers/photo_scan_providers.dart';

import 'support/i18n_test_helpers.dart';

final _png = Uint8List.fromList(
  base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=',
  ),
);

class _FakePicker implements PhotoPicker {
  @override
  Future<PickedPhoto?> pick(PhotoPickSource source) async {
    return PickedPhoto(bytes: _png, width: 1, height: 1, name: 'photo.png');
  }
}

class _FakePhotoScanApi implements PhotoScanApi {
  _FakePhotoScanApi(this.addResult);

  final DiscoverDto addResult;
  int deleteCalls = 0;

  @override
  Future<PhotoScanDto> scan({
    required Uint8List bytes,
    required String filename,
  }) async {
    return const PhotoScanDto(
      id: 'scan-1',
      width: 1200,
      height: 900,
      imageUrl: null,
      objects: [
        PhotoObjectDto(
          id: 'object-1',
          labelEn: 'cup',
          labelZh: '杯子',
          confidence: 0.96,
          box: [0.1, 0.2, 0.4, 0.7],
        ),
      ],
      warnings: [],
    );
  }

  @override
  Future<List<DiscoverDto>> add({
    required String scanId,
    required List<String> objectIds,
  }) async {
    return [addResult];
  }

  @override
  Future<void> delete(String scanId) async {
    deleteCalls += 1;
  }
}

void main() {
  testWidgets('scans a photo, selects a label, and returns it', (tester) async {
    final addResult = await MockDiscoverApi().createText(text: 'cup');
    final api = _FakePhotoScanApi(addResult);
    List<Discovery>? result;

    await pumpTemplateApp(
      tester,
      app: ProviderScope(
        overrides: [
          photoPickerProvider.overrideWithValue(_FakePicker()),
          photoScanApiProvider.overrideWithValue(api),
        ],
        child: MaterialApp(
          home: Scaffold(
            body: Builder(
              builder: (context) => Center(
                child: TextButton(
                  key: const Key('openPhoto'),
                  onPressed: () async {
                    result = await Navigator.of(context).push<List<Discovery>>(
                      MaterialPageRoute(
                        builder: (_) => const PhotoDiscoverPage(),
                      ),
                    );
                  },
                  child: const Text('Open photo'),
                ),
              ),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.byKey(const Key('openPhoto')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('photo.camera')), findsOneWidget);

    await tester.tap(find.byKey(const Key('photo.camera')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('photo.chip.object-1')), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('photo.chip.object-1')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('photo.chip.object-1')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('photo.add')));
    await tester.pumpAndSettle();

    expect(result, hasLength(1));
    expect(result!.single.word?.spelling, 'cup');
    expect(api.deleteCalls, 0);
  });
}
