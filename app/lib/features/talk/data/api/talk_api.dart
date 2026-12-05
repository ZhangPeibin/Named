import 'dart:convert';

import 'package:dio/dio.dart';

import '../../../../core/network/api_exception.dart';
import '../dto/talk_dto.dart';

abstract class TalkApi {
  Future<ConversationDto> createConversation({
    required String focusType,
    required String focusId,
  });

  Future<ConversationDto> fetch(String conversationId);

  Future<TalkMessageDto> openConversation(String conversationId);

  Future<TalkAudioDto> fetchMessageAudio({
    required String conversationId,
    required String messageId,
  });

  Future<ConversationDto> updateConversation({
    required String conversationId,
    required bool useMemory,
  });

  Future<TurnDto> sendMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  });

  Stream<TalkStreamEvent> streamMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  });

  Future<HelpSuggestionDto> helpExpression({
    required String conversationId,
    required String text,
  });
}

class RemoteTalkApi implements TalkApi {
  const RemoteTalkApi(this._dio);

  final Dio _dio;

  @override
  Future<ConversationDto> createConversation({
    required String focusType,
    required String focusId,
  }) async {
    return _guard(
      () => _dio.post<Map<String, dynamic>>(
        '/api/v1/conversations',
        data: {'focus_type': focusType, 'focus_id': focusId},
      ),
    );
  }

  @override
  Future<ConversationDto> fetch(String conversationId) async {
    return _guard(
      () => _dio.get<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId',
      ),
    );
  }

  @override
  Future<TalkMessageDto> openConversation(String conversationId) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId/opener',
        options: Options(receiveTimeout: const Duration(seconds: 45)),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Conversation opener response was empty',
        );
      }
      return TalkMessageDto.fromJson(data);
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
  Future<TalkAudioDto> fetchMessageAudio({
    required String conversationId,
    required String messageId,
  }) async {
    try {
      final response = await _dio.get<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId/messages/$messageId/audio',
        options: Options(receiveTimeout: const Duration(seconds: 15)),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Talk audio response was empty',
        );
      }
      return TalkAudioDto.fromJson(data);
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
  Future<ConversationDto> updateConversation({
    required String conversationId,
    required bool useMemory,
  }) async {
    return _guard(
      () => _dio.patch<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId',
        data: {'use_memory': useMemory},
      ),
    );
  }

  @override
  Future<HelpSuggestionDto> helpExpression({
    required String conversationId,
    required String text,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId/help',
        data: {'text': text},
        options: Options(receiveTimeout: const Duration(seconds: 45)),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Help response was empty',
        );
      }
      return HelpSuggestionDto.fromJson(data);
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
  Stream<TalkStreamEvent> streamMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) async* {
    try {
      final response = await _dio.post<ResponseBody>(
        '/api/v1/conversations/$conversationId/messages/stream',
        data: {
          'client_message_id': clientMessageId,
          'text': text,
          'source': 'text',
        },
        options: Options(
          responseType: ResponseType.stream,
          receiveTimeout: const Duration(seconds: 60),
          headers: const {Headers.acceptHeader: 'text/event-stream'},
        ),
      );
      final body = response.data;
      if (body == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Talk stream response was empty',
        );
      }
      String? eventName;
      final dataLines = <String>[];
      await for (final line
          in body.stream
              .cast<List<int>>()
              .transform(utf8.decoder)
              .transform(const LineSplitter())) {
        if (line.isEmpty) {
          if (eventName != null && dataLines.isNotEmpty) {
            final decoded = jsonDecode(dataLines.join('\n'));
            if (decoded is Map<String, dynamic>) {
              yield TalkStreamEvent.fromSse(eventName, decoded);
            }
          }
          eventName = null;
          dataLines.clear();
          continue;
        }
        if (line.startsWith('event:')) {
          eventName = line.substring(6).trim();
        } else if (line.startsWith('data:')) {
          dataLines.add(line.substring(5).trimLeft());
        }
      }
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
  Future<TurnDto> sendMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/conversations/$conversationId/messages',
        data: {
          'client_message_id': clientMessageId,
          'text': text,
          'source': 'text',
        },
        options: Options(receiveTimeout: const Duration(seconds: 45)),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Talk response was empty',
        );
      }
      return TurnDto.fromJson(data);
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

  Future<ConversationDto> _guard(
    Future<Response<Map<String, dynamic>>> Function() request,
  ) async {
    try {
      final response = await request();
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'Talk response was empty',
        );
      }
      return ConversationDto.fromJson(data);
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

class MockTalkApi implements TalkApi {
  MockTalkApi();

  final Map<String, List<TalkMessageDto>> _messages = {};
  var _nextConversation = 1;
  var _nextMessage = 1;

  @override
  Future<ConversationDto> createConversation({
    required String focusType,
    required String focusId,
  }) async {
    final id = 'mock-conversation-${_nextConversation++}';
    _messages[id] = [];
    return _conversation(id, focusType, focusId);
  }

  @override
  Future<ConversationDto> fetch(String conversationId) async {
    return _conversation(conversationId, 'word', 'mock-word');
  }

  @override
  Future<TalkMessageDto> openConversation(String conversationId) async {
    return const TalkMessageDto(
      id: 'mock-opener',
      role: 'assistant',
      text: 'What do you want to say about this?',
      nativeText: '关于这个，你想说点什么？',
      corrections: [],
      annotations: [],
    );
  }

  @override
  Future<TalkAudioDto> fetchMessageAudio({
    required String conversationId,
    required String messageId,
  }) async {
    return const TalkAudioDto(url: null, status: 'unavailable');
  }

  @override
  Future<ConversationDto> updateConversation({
    required String conversationId,
    required bool useMemory,
  }) async {
    return _conversation(
      conversationId,
      'word',
      'mock-word',
      useMemory: useMemory,
    );
  }

  @override
  Stream<TalkStreamEvent> streamMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) async* {
    final turn = await sendMessage(
      conversationId: conversationId,
      text: text,
      clientMessageId: clientMessageId,
    );
    yield TalkStreamEvent(type: 'final', turn: turn.toDomain());
    yield const TalkStreamEvent(type: 'done');
  }

  @override
  Future<TurnDto> sendMessage({
    required String conversationId,
    required String text,
    required String clientMessageId,
  }) async {
    final user = TalkMessageDto(
      id: 'mock-message-${_nextMessage++}',
      role: 'user',
      text: text,
      corrections: const [
        MessageCorrectionDto(
          original: 'I saw a tree.',
          suggestion: 'I saw a tree today.',
          note: '加一个时间词会更自然。',
        ),
      ],
      annotations: const [],
    );
    final assistant = TalkMessageDto(
      id: 'mock-message-${_nextMessage++}',
      role: 'assistant',
      text: 'That sounds like a small, real moment. What did you notice first?',
      nativeText: '那听起来像一个真实的小瞬间。你最先注意到了什么？',
      corrections: const [],
      annotations: const [
        MessageAnnotationDto(
          text: 'notice',
          kind: 'word',
          meaningZh: '注意到；察觉到',
        ),
      ],
    );
    _messages.putIfAbsent(conversationId, () => []).addAll([user, assistant]);
    return TurnDto(userMessage: user, assistantMessage: assistant);
  }

  @override
  Future<HelpSuggestionDto> helpExpression({
    required String conversationId,
    required String text,
  }) async {
    return const HelpSuggestionDto(
      naturalEnglish: 'This tree is beautiful.',
      note: '可以这样说。',
      alternatives: ['The tree is beautiful.'],
      audio: null,
    );
  }

  ConversationDto _conversation(
    String id,
    String focusType,
    String focusId, {
    bool useMemory = true,
  }) {
    return ConversationDto(
      id: id,
      title: focusType == 'scene' ? 'A moment from my day' : 'tree',
      focusType: focusType,
      focusId: focusId,
      status: 'active',
      useMemory: useMemory,
      messages: List<TalkMessageDto>.unmodifiable(_messages[id] ?? const []),
    );
  }
}
