import 'dart:typed_data';

import 'image_bytes_api.dart';

class ImageBytesRepository {
  ImageBytesRepository(this._api);

  final ImageBytesApi _api;
  final Map<String, Uint8List> _cache = {};

  Future<Uint8List> fetch(String url) async {
    final cached = _cache[url];
    if (cached != null) {
      return cached;
    }
    final bytes = Uint8List.fromList(await _api.fetch(url));
    _cache[url] = bytes;
    return bytes;
  }
}
