import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:named/core/media/media_providers.dart';
import 'package:named/core/media/photo_picker.dart';
import 'package:named/features/discover/data/api/discover_api.dart';
import 'package:named/features/discover/data/api/photo_scan_api.dart';
import 'package:named/features/discover/data/dto/discover_dto.dart';
import 'package:named/features/discover/data/dto/photo_scan_dto.dart';
import 'package:named/features/discover/providers/photo_scan_providers.dart';

final _png = Uint8List.fromList(
  base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=',
  ),
);

PhotoScanDto _scan() {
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
      PhotoObjectDto(
        id: 'object-2',
        labelEn: 'table',
        labelZh: '桌子',
        confidence: 0.9,
        box: [0.05, 0.6, 0.95, 0.98],
      ),
      PhotoObjectDto(
        id: 'object-3',
        labelEn: 'window',
        labelZh: '窗户',
        confidence: 0.8,
        box: [0.7, 0.1, 0.98, 0.5],
      ),
      PhotoObjectDto(
        id: 'object-4',
        labelEn: 'plant',
        labelZh: '植物',
        confidence: 0.7,
        box: [0.0, 0.0, 0.2, 0.3],
      ),
    ],
    warnings: [],
  );
}

class _FakePicker implements PhotoPicker {
  int calls = 0;

  @override
  Future<PickedPhoto?> pick(PhotoPickSource source) async {
    calls += 1;
    return PickedPhoto(bytes: _png, width: 1, height: 1, name: 'photo.png');
  }
}

class _FakePhotoScanApi implements PhotoScanApi {
  _FakePhotoScanApi({this.addResults = const []});

  int deleteCalls = 0;
  List<DiscoverDto> addResults;

  @override
  Future<PhotoScanDto> scan({
    required Uint8List bytes,
    required String filename,
  }) async {
    return _scan();
  }

  @override
  Future<List<DiscoverDto>> add({
    required String scanId,
    required List<String> objectIds,
  }) async {
    return addResults;
  }

  @override
  Future<void> delete(String scanId) async {
    deleteCalls += 1;
  }
}

void main() {
  test('scans, caps selection, adds, and discards unused scans', () async {
    final api = _FakePhotoScanApi();
    final picker = _FakePicker();
    final container = ProviderContainer(
      overrides: [
        photoPickerProvider.overrideWithValue(picker),
        photoScanApiProvider.overrideWithValue(api),
      ],
    );
    addTearDown(container.dispose);
    final controller = container.read(photoScanControllerProvider.notifier);

    await controller.pick(PhotoPickSource.camera);

    var state = container.read(photoScanControllerProvider);
    expect(picker.calls, 1);
    expect(state.isScanning, isFalse);
    expect(state.scan?.objects, hasLength(4));

    controller.toggle('object-1');
    controller.toggle('object-2');
    controller.toggle('object-3');
    controller.toggle('object-4');

    state = container.read(photoScanControllerProvider);
    expect(state.selected, hasLength(3));
    expect(state.error, PhotoScanError.selectionLimit);

    controller.toggle('object-1');
    state = container.read(photoScanControllerProvider);
    expect(state.selected, hasLength(2));
    expect(state.error, isNull);

    await controller.discardIfUnused();
    expect(api.deleteCalls, 1);
    expect(container.read(photoScanControllerProvider).scan, isNull);
  });

  test('addSelected returns word discoveries', () async {
    final addResults = [
      await _mockDiscovery('cup'),
      await _mockDiscovery('table'),
    ];
    final api = _FakePhotoScanApi(addResults: addResults);
    final picker = _FakePicker();
    final container = ProviderContainer(
      overrides: [
        photoPickerProvider.overrideWithValue(picker),
        photoScanApiProvider.overrideWithValue(api),
      ],
    );
    addTearDown(container.dispose);
    final controller = container.read(photoScanControllerProvider.notifier);

    await controller.pick(PhotoPickSource.gallery);
    controller.toggle('object-1');
    controller.toggle('object-2');
    final items = await controller.addSelected();

    expect(items, hasLength(2));
    expect(items!.map((item) => item.word?.spelling), ['cup', 'table']);
  });
}

Future<DiscoverDto> _mockDiscovery(String text) {
  return MockDiscoverApi().createText(text: text);
}
