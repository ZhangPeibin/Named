const maxPhotoSelection = 3;

class PhotoObject {
  const PhotoObject({
    required this.id,
    required this.labelEn,
    required this.labelZh,
    required this.confidence,
    required this.box,
  });

  final String id;
  final String labelEn;
  final String labelZh;
  final double confidence;
  final List<double> box;

  bool get hasBox => box.length == 4;
}

class PhotoScan {
  const PhotoScan({
    required this.id,
    required this.width,
    required this.height,
    required this.imageUrl,
    required this.objects,
    required this.warnings,
  });

  final String id;
  final int width;
  final int height;
  final String? imageUrl;
  final List<PhotoObject> objects;
  final List<String> warnings;

  bool get hasObjects => objects.isNotEmpty;
}
