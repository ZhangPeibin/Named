import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';

enum PhotoPickSource { camera, gallery }

class PickedPhoto {
  const PickedPhoto({
    required this.bytes,
    required this.width,
    required this.height,
    required this.name,
  });

  final Uint8List bytes;
  final int width;
  final int height;
  final String name;
}

class PhotoPickException implements Exception {
  const PhotoPickException(this.code);

  final String code;

  bool get isPermissionDenied =>
      code == 'camera_access_denied' || code == 'photo_access_denied';
}

abstract class PhotoPicker {
  Future<PickedPhoto?> pick(PhotoPickSource source);
}

class DevicePhotoPicker implements PhotoPicker {
  DevicePhotoPicker({ImagePicker? picker}) : _picker = picker ?? ImagePicker();

  final ImagePicker _picker;

  @override
  Future<PickedPhoto?> pick(PhotoPickSource source) async {
    try {
      final file = await _picker.pickImage(
        source: source == PhotoPickSource.camera
            ? ImageSource.camera
            : ImageSource.gallery,
        maxWidth: 2048,
        maxHeight: 2048,
        imageQuality: 90,
      );
      if (file == null) {
        return null;
      }
      final bytes = await file.readAsBytes();
      final dimensions = await _decodeDimensions(bytes);
      return PickedPhoto(
        bytes: bytes,
        width: dimensions.$1,
        height: dimensions.$2,
        name: file.name,
      );
    } on PlatformException catch (error) {
      throw PhotoPickException(error.code);
    }
  }

  Future<(int, int)> _decodeDimensions(Uint8List bytes) async {
    final codec = await ui.instantiateImageCodec(bytes);
    final frame = await codec.getNextFrame();
    final width = frame.image.width;
    final height = frame.image.height;
    frame.image.dispose();
    return (width, height);
  }
}
