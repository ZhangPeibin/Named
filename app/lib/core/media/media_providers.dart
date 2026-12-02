import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'photo_picker.dart';

final photoPickerProvider = Provider<PhotoPicker>((ref) {
  return DevicePhotoPicker();
});
