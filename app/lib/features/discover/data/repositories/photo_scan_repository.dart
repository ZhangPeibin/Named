import 'dart:typed_data';

import '../../domain/discover.dart';
import '../../domain/photo_scan.dart';
import '../api/photo_scan_api.dart';

class PhotoScanRepository {
  const PhotoScanRepository(this._api);

  final PhotoScanApi _api;

  Future<PhotoScan> scan({
    required Uint8List bytes,
    required String filename,
  }) async {
    return (await _api.scan(bytes: bytes, filename: filename)).toDomain();
  }

  Future<List<Discovery>> add({
    required String scanId,
    required List<String> objectIds,
  }) async {
    final items = await _api.add(scanId: scanId, objectIds: objectIds);
    return items.map((item) => item.toDomain()).toList();
  }

  Future<void> delete(String scanId) {
    return _api.delete(scanId);
  }
}
