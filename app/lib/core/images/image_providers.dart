import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers/dio_provider.dart';
import 'image_bytes_api.dart';
import 'image_bytes_repository.dart';

final imageBytesApiProvider = Provider<ImageBytesApi>((ref) {
  return RemoteImageBytesApi(ref.watch(dioProvider));
});

final imageBytesRepositoryProvider = Provider<ImageBytesRepository>((ref) {
  return ImageBytesRepository(ref.watch(imageBytesApiProvider));
});
