import '../../domain/discover.dart';
import '../api/discover_api.dart';

class DiscoverRepository {
  const DiscoverRepository(this._api);

  final DiscoverApi _api;

  Future<Discovery> createText({required String text, String? context}) async {
    return (await _api.createText(text: text, context: context)).toDomain();
  }

  Stream<DiscoveryStreamEvent> streamText({
    required String text,
    String? context,
  }) async* {
    await for (final event in _api.streamText(text: text, context: context)) {
      yield DiscoveryStreamEvent(
        type: event.type,
        kind: event.kind,
        labelEn: event.labelEn,
        labelZh: event.labelZh,
        confidence: event.confidence,
        discovery: event.discovery?.toDomain(),
        code: event.code,
        message: event.message,
      );
    }
  }

  Future<Discovery> fetch(String discoveryId) async {
    return (await _api.fetch(discoveryId)).toDomain();
  }

  Future<Discovery> focus({
    required String discoveryId,
    String? candidateId,
    String? labelEn,
    bool wholeScene = false,
  }) async {
    return (await _api.focus(
      discoveryId: discoveryId,
      candidateId: candidateId,
      labelEn: labelEn,
      wholeScene: wholeScene,
    )).toDomain();
  }
}
