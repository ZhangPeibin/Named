import '../../domain/practice_word.dart';
import '../api/practice_api.dart';

class PracticeRepository {
  const PracticeRepository(this._api);

  final PracticeApi _api;

  Future<PracticeWord> next() async {
    return (await _api.next()).toDomain();
  }

  Future<int> complete(String wordId) async {
    return (await _api.complete(wordId)).practiceCount;
  }

  Future<PracticeReply> reply({
    required String wordId,
    required String text,
    required List<PracticeTurn> history,
  }) async {
    return (await _api.reply(
      wordId: wordId,
      text: text,
      history: history,
    )).toDomain();
  }

  Stream<PracticeStreamEvent> streamReply({
    required String wordId,
    required String text,
    required List<PracticeTurn> history,
  }) async* {
    await for (final event in _api.streamReply(
      wordId: wordId,
      text: text,
      history: history,
    )) {
      yield PracticeStreamEvent(
        type: event.type,
        text: event.text,
        reply: event.reply?.toDomain(),
        code: event.code,
        message: event.message,
      );
    }
  }
}
