import '../../domain/photo_scan.dart';

class PhotoObjectDto {
  const PhotoObjectDto({
    required this.id,
    required this.labelEn,
    required this.labelZh,
    required this.confidence,
    required this.box,
  });

  factory PhotoObjectDto.fromJson(Map<String, dynamic> json) {
    final rawBox = json['box'] as List<dynamic>? ?? const [];
    return PhotoObjectDto(
      id: json['id'] as String? ?? '',
      labelEn: json['label_en'] as String? ?? '',
      labelZh: json['label_zh'] as String? ?? '',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0,
      box: rawBox
          .whereType<num>()
          .map((value) => value.toDouble())
          .toList(growable: false),
    );
  }

  final String id;
  final String labelEn;
  final String labelZh;
  final double confidence;
  final List<double> box;

  PhotoObject toDomain() {
    return PhotoObject(
      id: id,
      labelEn: labelEn,
      labelZh: labelZh,
      confidence: confidence,
      box: box,
    );
  }
}

class PhotoScanDto {
  const PhotoScanDto({
    required this.id,
    required this.width,
    required this.height,
    required this.imageUrl,
    required this.objects,
    required this.warnings,
  });

  factory PhotoScanDto.fromJson(Map<String, dynamic> json) {
    return PhotoScanDto(
      id: json['id'] as String? ?? '',
      width: (json['width'] as num?)?.toInt() ?? 0,
      height: (json['height'] as num?)?.toInt() ?? 0,
      imageUrl: json['image_url'] as String?,
      objects: (json['objects'] as List<dynamic>? ?? const [])
          .whereType<Map<String, dynamic>>()
          .map(PhotoObjectDto.fromJson)
          .toList(),
      warnings: (json['warnings'] as List<dynamic>? ?? const [])
          .whereType<String>()
          .toList(),
    );
  }

  final String id;
  final int width;
  final int height;
  final String? imageUrl;
  final List<PhotoObjectDto> objects;
  final List<String> warnings;

  PhotoScan toDomain() {
    return PhotoScan(
      id: id,
      width: width,
      height: height,
      imageUrl: imageUrl,
      objects: objects.map((object) => object.toDomain()).toList(),
      warnings: warnings,
    );
  }
}
