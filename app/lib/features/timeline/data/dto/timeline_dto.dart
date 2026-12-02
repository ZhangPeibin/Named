import '../../../discover/data/dto/discover_dto.dart';
import '../../domain/timeline_item.dart';

sealed class TimelineItemDto {
  const TimelineItemDto();

  TimelineItem toDomain();
}

class TimelineWordItemDto extends TimelineItemDto {
  const TimelineWordItemDto({
    required this.id,
    required this.createdAt,
    required this.inputText,
    required this.wordId,
    required this.word,
    required this.audio,
    required this.conversationId,
    this.imageUrl,
  });

  factory TimelineWordItemDto.fromJson(Map<String, dynamic> json) {
    final rawWord = json['word'];
    final rawAudio = json['audio'];
    return TimelineWordItemDto(
      id: json['id'] as String? ?? '',
      createdAt: _parseDate(json['created_at']),
      inputText: json['input_text'] as String?,
      wordId: json['word_id'] as String?,
      word: rawWord is Map<String, dynamic>
          ? DiscoveredWordDto.fromJson(rawWord)
          : null,
      audio: rawAudio is Map<String, dynamic>
          ? WordAudioDto.fromJson(rawAudio)
          : null,
      conversationId: json['conversation_id'] as String?,
      imageUrl: json['image_url'] as String?,
    );
  }

  final String id;
  final DateTime createdAt;
  final String? inputText;
  final String? wordId;
  final DiscoveredWordDto? word;
  final WordAudioDto? audio;
  final String? conversationId;
  final String? imageUrl;

  @override
  TimelineItem toDomain() {
    return TimelineWordItem(
      id: id,
      createdAt: createdAt,
      inputText: inputText,
      wordId: wordId,
      word: word?.toDomain(),
      audio: audio?.toDomain(),
      conversationId: conversationId,
      imageUrl: imageUrl,
    );
  }
}

class TimelineSceneItemDto extends TimelineItemDto {
  const TimelineSceneItemDto({
    required this.id,
    required this.createdAt,
    required this.inputText,
    required this.inputLanguage,
    required this.scene,
    required this.audio,
    required this.conversationId,
    this.imageUrl,
  });

  factory TimelineSceneItemDto.fromJson(Map<String, dynamic> json) {
    final rawScene = json['scene'];
    final rawAudio = json['audio'] ?? json['scene_audio'];
    return TimelineSceneItemDto(
      id: json['id'] as String? ?? '',
      createdAt: _parseDate(json['created_at']),
      inputText: json['input_text'] as String?,
      inputLanguage: json['input_language'] as String?,
      scene: rawScene is Map<String, dynamic>
          ? ScenePayloadDto.fromJson(rawScene)
          : null,
      audio: rawAudio is Map<String, dynamic>
          ? SceneAudioDto.fromJson(rawAudio)
          : null,
      conversationId: json['conversation_id'] as String?,
      imageUrl: json['image_url'] as String?,
    );
  }

  final String id;
  final DateTime createdAt;
  final String? inputText;
  final String? inputLanguage;
  final ScenePayloadDto? scene;
  final SceneAudioDto? audio;
  final String? conversationId;
  final String? imageUrl;

  @override
  TimelineItem toDomain() {
    final scene = this.scene;
    if (scene == null) {
      throw StateError('Scene timeline item is missing scene content');
    }
    return TimelineSceneItem(
      id: id,
      createdAt: createdAt,
      inputText: inputText,
      inputLanguage: inputLanguage,
      scene: scene.toDomain(),
      audio: audio?.toDomain(),
      conversationId: conversationId,
      imageUrl: imageUrl,
    );
  }
}

class TimelineTalkItemDto extends TimelineItemDto {
  const TimelineTalkItemDto({
    required this.id,
    required this.createdAt,
    required this.conversationId,
    required this.title,
    required this.lastMessageRole,
    required this.lastMessageText,
    required this.messageCount,
  });

  factory TimelineTalkItemDto.fromJson(Map<String, dynamic> json) {
    final lastMessage =
        json['last_message'] as Map<String, dynamic>? ??
        const <String, dynamic>{};
    return TimelineTalkItemDto(
      id: json['id'] as String? ?? '',
      createdAt: _parseDate(json['created_at']),
      conversationId: json['conversation_id'] as String? ?? '',
      title: json['title'] as String? ?? 'Talk',
      lastMessageRole: lastMessage['role'] as String? ?? 'assistant',
      lastMessageText: lastMessage['text'] as String? ?? '',
      messageCount: (json['message_count'] as num?)?.toInt() ?? 0,
    );
  }

  final String id;
  final DateTime createdAt;
  final String conversationId;
  final String title;
  final String lastMessageRole;
  final String lastMessageText;
  final int messageCount;

  @override
  TimelineItem toDomain() {
    return TimelineTalkItem(
      id: id,
      createdAt: createdAt,
      conversationId: conversationId,
      title: title,
      lastMessageRole: lastMessageRole,
      lastMessageText: lastMessageText,
      messageCount: messageCount,
    );
  }
}

class TimelineDailyItemDto extends TimelineItemDto {
  const TimelineDailyItemDto({
    required this.id,
    required this.createdAt,
    required this.readingDate,
    required this.title,
    required this.completed,
    required this.wordCount,
    required this.streak,
  });

  factory TimelineDailyItemDto.fromJson(Map<String, dynamic> json) {
    return TimelineDailyItemDto(
      id: json['id'] as String? ?? '',
      createdAt: _parseDate(json['created_at']),
      readingDate: _parseDate(json['reading_date']),
      title: json['title'] as String?,
      completed: json['completed'] as bool? ?? false,
      wordCount: (json['word_count'] as num?)?.toInt() ?? 0,
      streak: (json['streak'] as num?)?.toInt() ?? 0,
    );
  }

  final String id;
  final DateTime createdAt;
  final DateTime readingDate;
  final String? title;
  final bool completed;
  final int wordCount;
  final int streak;

  @override
  TimelineItem toDomain() {
    return TimelineDailyItem(
      id: id,
      createdAt: createdAt,
      readingDate: readingDate,
      title: title,
      completed: completed,
      wordCount: wordCount,
      streak: streak,
    );
  }
}

class TimelineQuestionItemDto extends TimelineItemDto {
  const TimelineQuestionItemDto({
    required this.id,
    required this.createdAt,
    required this.title,
    required this.lastText,
    required this.contextType,
  });

  factory TimelineQuestionItemDto.fromJson(Map<String, dynamic> json) {
    return TimelineQuestionItemDto(
      id: json['id'] as String? ?? '',
      createdAt: _parseDate(json['created_at']),
      title: json['title'] as String? ?? '',
      lastText: json['last_text'] as String? ?? '',
      contextType: json['context_type'] as String?,
    );
  }

  final String id;
  final DateTime createdAt;
  final String title;
  final String lastText;
  final String? contextType;

  @override
  TimelineItem toDomain() {
    return TimelineQuestionItem(
      id: id,
      createdAt: createdAt,
      title: title,
      lastText: lastText,
      contextType: contextType,
    );
  }
}

class TimelineResponseDto {
  const TimelineResponseDto({required this.items, required this.nextCursor});

  factory TimelineResponseDto.fromJson(Map<String, dynamic> json) {
    final items = <TimelineItemDto>[];
    for (final raw in json['items'] as List<dynamic>? ?? const []) {
      if (raw is! Map<String, dynamic>) {
        continue;
      }
      final type = raw['type'];
      if (type == 'word') {
        items.add(TimelineWordItemDto.fromJson(raw));
      } else if (type == 'scene') {
        items.add(TimelineSceneItemDto.fromJson(raw));
      } else if (type == 'talk') {
        items.add(TimelineTalkItemDto.fromJson(raw));
      } else if (type == 'daily') {
        items.add(TimelineDailyItemDto.fromJson(raw));
      } else if (type == 'question') {
        items.add(TimelineQuestionItemDto.fromJson(raw));
      }
    }
    return TimelineResponseDto(
      items: items,
      nextCursor: json['next_cursor'] as String?,
    );
  }

  final List<TimelineItemDto> items;
  final String? nextCursor;

  TimelinePage toDomain() {
    return TimelinePage(
      items: items.map((item) => item.toDomain()).toList(),
      nextCursor: nextCursor,
    );
  }
}

DateTime _parseDate(Object? value) {
  if (value is String) {
    return DateTime.tryParse(value) ?? DateTime.now();
  }
  return DateTime.now();
}
