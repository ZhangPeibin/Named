import '../../domain/talk.dart';
import '../api/talk_api.dart';
import '../dto/talk_dto.dart';

class TalkRepository {
  const TalkRepository(this._api);

  final TalkApi _api;

  Future<Conversation> createConversation({
    required String focusType,
    required String focusId,
  }) async {
    return (await _api.createConversation(
      focusType: focusType,
      focusId: focusId,
    )).toDomain();
  }

  Future<Conversation> fetch(String conversationId) async {
    return (await _api.fetch(conversationId)).toDomain();
  }

  Future<TalkMessage> openConversation(String conversationId) async {
    return (await _api.openConversation(conversationId)).toDomain();
  }

  Future<TalkAudio> fetchMessageAudio({
    required String conversationId,
    required String messageId,
  }) async {
    return (await _api.fetchMessageAudio(
      conversationId: conversationId,
      messageId: messageId,
    )).toDomain();
  }

  Future<Conversation> setUseMemory({
    required String conversationId,
    required bool useMemory,
  }) async {
    return (await _api.updateConversation(
      conversationId: conversationId,
      useMemory: useMemory,
    )).toDomain();
  }

  Future<HelpSuggestion> helpExpression({
    required String conversationId,
    required String text,
  }) async {
    return (await _api.helpExpression(
      conversationId: conversationId,
      text: text,
    )).toDomain();
  }

  Future<Turn> sendMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) async {
    return (await _api.sendMessage(
      conversationId: conversationId,
      text: text,
      clientMessageId: clientMessageId,
    )).toDomain();
  }

  Stream<TalkStreamEvent> streamMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) {
    return _api.streamMessage(
      conversationId: conversationId,
      text: text,
      clientMessageId: clientMessageId,
    );
  }
}
