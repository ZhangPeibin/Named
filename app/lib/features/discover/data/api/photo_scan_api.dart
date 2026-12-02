import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../../../../core/network/api_exception.dart';
import '../dto/discover_dto.dart';
import '../dto/photo_scan_dto.dart';
import 'discover_api.dart';

abstract class PhotoScanApi {
  Future<PhotoScanDto> scan({
    required Uint8List bytes,
    required String filename,
  });

  Future<List<DiscoverDto>> add({
    required String scanId,
    required List<String> objectIds,
  });

  Future<void> delete(String scanId);
}

class RemotePhotoScanApi implements PhotoScanApi {
  const RemotePhotoScanApi(this._dio);

  final Dio _dio;

  @override
  Future<PhotoScanDto> scan({
    required Uint8List bytes,
    required String filename,
  }) async {
    final form = FormData.fromMap({
      'image': MultipartFile.fromBytes(bytes, filename: filename),
    });
    return _guardScan(
      () => _dio.post<Map<String, dynamic>>(
        '/api/v1/photo-scans',
        data: form,
        options: Options(
          sendTimeout: const Duration(seconds: 60),
          receiveTimeout: const Duration(seconds: 60),
        ),
      ),
    );
  }

  @override
  Future<List<DiscoverDto>> add({
    required String scanId,
    required List<String> objectIds,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/photo-scans/$scanId/add',
        data: {'object_ids': objectIds},
        options: Options(receiveTimeout: const Duration(seconds: 90)),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Photo scan response was empty',
        );
      }
      return (data['items'] as List<dynamic>? ?? const [])
          .whereType<Map<String, dynamic>>()
          .map(DiscoverDto.fromJson)
          .toList();
    } on DioException catch (error) {
      final apiException = error.error;
      if (apiException is ApiException) {
        throw apiException;
      }
      throw ApiException.fromDioException(error);
    } on FormatException catch (error) {
      throw ApiException(
        type: ApiExceptionType.badResponse,
        message: error.message,
      );
    }
  }

  @override
  Future<void> delete(String scanId) async {
    try {
      await _dio.delete<void>('/api/v1/photo-scans/$scanId');
    } on DioException catch (error) {
      final apiException = error.error;
      if (apiException is ApiException) {
        throw apiException;
      }
      throw ApiException.fromDioException(error);
    }
  }

  Future<PhotoScanDto> _guardScan(
    Future<Response<Map<String, dynamic>>> Function() request,
  ) async {
    try {
      final response = await request();
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Photo scan response was empty',
        );
      }
      return PhotoScanDto.fromJson(data);
    } on DioException catch (error) {
      final apiException = error.error;
      if (apiException is ApiException) {
        throw apiException;
      }
      throw ApiException.fromDioException(error);
    } on FormatException catch (error) {
      throw ApiException(
        type: ApiExceptionType.badResponse,
        message: error.message,
      );
    }
  }
}

class MockPhotoScanApi implements PhotoScanApi {
  MockPhotoScanApi() : _discover = MockDiscoverApi();

  final MockDiscoverApi _discover;
  final Map<String, String> _labels = {
    'mock-cup': 'cup',
    'mock-table': 'table',
  };

  @override
  Future<PhotoScanDto> scan({
    required Uint8List bytes,
    required String filename,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 400));
    return const PhotoScanDto(
      id: 'mock-photo-scan',
      width: 1200,
      height: 900,
      imageUrl: null,
      objects: [
        PhotoObjectDto(
          id: 'mock-cup',
          labelEn: 'cup',
          labelZh: '杯子',
          confidence: 0.96,
          box: [0.18, 0.3, 0.46, 0.72],
        ),
        PhotoObjectDto(
          id: 'mock-table',
          labelEn: 'table',
          labelZh: '桌子',
          confidence: 0.9,
          box: [0.05, 0.62, 0.95, 0.98],
        ),
      ],
      warnings: [],
    );
  }

  @override
  Future<List<DiscoverDto>> add({
    required String scanId,
    required List<String> objectIds,
  }) async {
    final results = <DiscoverDto>[];
    for (final objectId in objectIds) {
      final label = _labels[objectId];
      if (label == null) {
        continue;
      }
      final result = await _discover.createText(text: label);
      results.add(result.copyWith(id: 'mock-photo-$objectId'));
    }
    return results;
  }

  @override
  Future<void> delete(String scanId) async {}
}
