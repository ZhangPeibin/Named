import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/media/media_providers.dart';
import '../../../core/media/photo_picker.dart';
import '../../../core/providers/app_config_provider.dart';
import '../../../core/providers/dio_provider.dart';
import '../data/api/photo_scan_api.dart';
import '../data/repositories/photo_scan_repository.dart';
import '../domain/discover.dart';
import '../domain/photo_scan.dart';

enum PhotoScanError {
  permissionDenied,
  pickerFailed,
  scanFailed,
  addFailed,
  selectionLimit,
}

class PhotoScanState {
  const PhotoScanState({
    this.photo,
    this.scan,
    this.selected = const {},
    this.isPicking = false,
    this.isScanning = false,
    this.isAdding = false,
    this.error,
  });

  final PickedPhoto? photo;
  final PhotoScan? scan;
  final Set<String> selected;
  final bool isPicking;
  final bool isScanning;
  final bool isAdding;
  final PhotoScanError? error;

  bool get canAdd => scan != null && selected.isNotEmpty && !isAdding;

  PhotoScanState copyWith({
    PickedPhoto? photo,
    PhotoScan? scan,
    Set<String>? selected,
    bool? isPicking,
    bool? isScanning,
    bool? isAdding,
    PhotoScanError? error,
    bool clearError = false,
    bool clearScan = false,
  }) {
    return PhotoScanState(
      photo: photo ?? this.photo,
      scan: clearScan ? null : (scan ?? this.scan),
      selected: selected ?? this.selected,
      isPicking: isPicking ?? this.isPicking,
      isScanning: isScanning ?? this.isScanning,
      isAdding: isAdding ?? this.isAdding,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

final photoScanApiProvider = Provider<PhotoScanApi>((ref) {
  final config = ref.watch(appConfigProvider);
  if (config.useMockApi) {
    return MockPhotoScanApi();
  }
  return RemotePhotoScanApi(ref.watch(dioProvider));
});

final photoScanRepositoryProvider = Provider<PhotoScanRepository>((ref) {
  return PhotoScanRepository(ref.watch(photoScanApiProvider));
});

final photoScanControllerProvider =
    NotifierProvider<PhotoScanController, PhotoScanState>(
      PhotoScanController.new,
    );

class PhotoScanController extends Notifier<PhotoScanState> {
  @override
  PhotoScanState build() {
    return const PhotoScanState();
  }

  void reset() {
    state = const PhotoScanState();
  }

  Future<void> pick(PhotoPickSource source) async {
    if (state.isPicking || state.isScanning || state.isAdding) {
      return;
    }
    if (state.scan != null) {
      await discardIfUnused();
    }
    state = const PhotoScanState(isPicking: true);
    try {
      final photo = await ref.read(photoPickerProvider).pick(source);
      if (photo == null) {
        state = state.copyWith(isPicking: false);
        return;
      }
      state = PhotoScanState(photo: photo, isScanning: true);
      await _scan(photo);
    } on PhotoPickException catch (error) {
      state = PhotoScanState(
        isPicking: false,
        error: error.isPermissionDenied
            ? PhotoScanError.permissionDenied
            : PhotoScanError.pickerFailed,
      );
    } catch (_) {
      state = const PhotoScanState(
        isPicking: false,
        error: PhotoScanError.pickerFailed,
      );
    }
  }

  Future<void> retry() async {
    final photo = state.photo;
    if (photo == null || state.isScanning || state.isAdding) {
      return;
    }
    state = state.copyWith(
      isScanning: true,
      clearError: true,
      clearScan: true,
      selected: const {},
    );
    await _scan(photo);
  }

  Future<void> _scan(PickedPhoto photo) async {
    try {
      final scan = await ref
          .read(photoScanRepositoryProvider)
          .scan(bytes: photo.bytes, filename: photo.name);
      state = state.copyWith(
        scan: scan,
        isScanning: false,
        clearError: true,
        selected: const {},
      );
    } catch (_) {
      state = state.copyWith(
        isScanning: false,
        error: PhotoScanError.scanFailed,
      );
    }
  }

  void toggle(String objectId) {
    final selected = {...state.selected};
    if (selected.remove(objectId)) {
      state = state.copyWith(selected: selected, clearError: true);
      return;
    }
    if (selected.length >= maxPhotoSelection) {
      state = state.copyWith(error: PhotoScanError.selectionLimit);
      return;
    }
    selected.add(objectId);
    state = state.copyWith(selected: selected, clearError: true);
  }

  Future<List<Discovery>?> addSelected() async {
    final scan = state.scan;
    if (scan == null || state.selected.isEmpty || state.isAdding) {
      return null;
    }
    state = state.copyWith(isAdding: true, clearError: true);
    try {
      final items = await ref
          .read(photoScanRepositoryProvider)
          .add(scanId: scan.id, objectIds: state.selected.toList());
      state = state.copyWith(isAdding: false);
      return items;
    } catch (_) {
      state = state.copyWith(isAdding: false, error: PhotoScanError.addFailed);
      return null;
    }
  }

  Future<void> discardIfUnused() async {
    final scan = state.scan;
    if (scan == null) {
      reset();
      return;
    }
    try {
      await ref.read(photoScanRepositoryProvider).delete(scan.id);
    } catch (_) {}
    reset();
  }
}
