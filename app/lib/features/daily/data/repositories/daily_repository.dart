import '../../../../core/network/api_exception.dart';
import '../../domain/daily_read.dart';
import '../api/daily_api.dart';

class DailyRepository {
  const DailyRepository(this._api);

  final DailyApi _api;

  Future<DailyRead> fetchToday({DateTime? date}) async {
    final dto = await _api.fetchToday(date: date);
    return dto.toDomain();
  }

  Stream<DailyRead> streamToday({DateTime? date}) async* {
    var passage = '';
    final now = DateTime.now();
    try {
      await for (final event in _api.streamToday(date: date)) {
        if (event.type == 'delta') {
          passage += event.text ?? '';
          yield DailyRead(
            date: date ?? now,
            title: '',
            passage: passage,
            targetWords: const [],
            question: null,
            audioUrl: null,
          );
        } else if (event.type == 'final' && event.read != null) {
          yield event.read!.toDomain();
        } else if (event.type == 'error') {
          throw ApiException(
            type: ApiExceptionType.badResponse,
            message: event.message ?? 'The daily stream failed.',
          );
        }
      }
    } on ApiException catch (error) {
      if (error.statusCode == 404 || error.statusCode == 405) {
        yield await fetchToday(date: date);
        return;
      }
      rethrow;
    }
  }

  Future<DailyTranslation> fetchTranslation({DateTime? date}) async {
    final dto = await _api.fetchTranslation(date: date);
    return dto.toDomain();
  }

  Future<DailyCompletion> complete({int? durationSeconds}) async {
    final dto = await _api.complete(durationSeconds: durationSeconds);
    return dto.toDomain();
  }
}
