import 'package:flutter_test/flutter_test.dart';
import 'package:named/features/discover/data/dto/photo_scan_dto.dart';

void main() {
  test('parses photo scan objects and normalized boxes', () {
    final scan = PhotoScanDto.fromJson({
      'id': 'scan-1',
      'width': 1200,
      'height': 900,
      'image_url': '/api/v1/images/photo-scans/scan-1.jpg',
      'objects': [
        {
          'id': 'object-1',
          'label_en': 'cup',
          'label_zh': '杯子',
          'confidence': 0.96,
          'box': [0.1, 0.2, 0.4, 0.7],
        },
      ],
      'warnings': ['One label could not be placed.'],
    }).toDomain();

    expect(scan.id, 'scan-1');
    expect(scan.width, 1200);
    expect(scan.height, 900);
    expect(scan.imageUrl, '/api/v1/images/photo-scans/scan-1.jpg');
    expect(scan.objects, hasLength(1));
    expect(scan.objects.single.labelEn, 'cup');
    expect(scan.objects.single.box, [0.1, 0.2, 0.4, 0.7]);
    expect(scan.warnings, ['One label could not be placed.']);
  });

  test('keeps objects without a usable box', () {
    final scan = PhotoScanDto.fromJson({
      'id': 'scan-2',
      'width': 800,
      'height': 600,
      'objects': [
        {
          'id': 'object-2',
          'label_en': 'table',
          'label_zh': '桌子',
          'confidence': 0.8,
          'box': <double>[],
        },
      ],
    }).toDomain();

    expect(scan.objects.single.hasBox, isFalse);
  });
}
