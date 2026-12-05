import '../../discover/domain/discover.dart';

sealed class TimelineItem {
  const TimelineItem({required this.createdAt});

  final DateTime createdAt;
}

class TimelinePendingItem extends TimelineItem {
  const TimelinePendingItem({
    required this.id,
    required this.inputText,
    required super.createdAt,
    this.label,
    this.kind,
  });

  final String id;
  final String inputText;
  final String? label;
  final String? kind;
}

class TimelineWordItem extends TimelineItem {
  const TimelineWordItem({
    required this.id,
    required super.createdAt,
    required this.inputText,
    required this.wordId,
    required this.word,
    required this.audio,
    required this.conversationId,
    this.imageUrl,
  });

  final String id;
  final String? inputText;
  final String? wordId;
  final DiscoveredWord? word;
  final WordAudio? audio;
  final String? conversationId;
  final String? imageUrl;

  TimelineWordItem copyWith({String? conversationId}) {
    return TimelineWordItem(
      id: id,
      createdAt: createdAt,
      inputText: inputText,
      wordId: wordId,
      word: word,
      audio: audio,
      conversationId: conversationId ?? this.conversationId,
      imageUrl: imageUrl,
    );
  }
}

class TimelineSceneItem extends TimelineItem {
  const TimelineSceneItem({
    required this.id,
    required super.createdAt,
    required this.inputText,
    required this.inputLanguage,
    required this.scene,
    required this.audio,
    required this.conversationId,
    this.imageUrl,
  });

  final String id;
  final String? inputText;
  final String? inputLanguage;
  final ScenePayload scene;
  final SceneAudio? audio;
  final String? conversationId;
  final String? imageUrl;

  TimelineSceneItem copyWith({String? conversationId}) {
    return TimelineSceneItem(
      id: id,
      createdAt: createdAt,
      inputText: inputText,
      inputLanguage: inputLanguage,
      scene: scene,
      audio: audio,
      conversationId: conversationId ?? this.conversationId,
      imageUrl: imageUrl,
    );
  }
}

class TimelineTalkItem extends TimelineItem {
  const TimelineTalkItem({
    required this.id,
    required super.createdAt,
    required this.conversationId,
    required this.title,
    required this.lastMessageRole,
    required this.lastMessageText,
    required this.messageCount,
  });

  final String id;
  final String conversationId;
  final String title;
  final String lastMessageRole;
  final String lastMessageText;
  final int messageCount;

  TimelineTalkItem copyWith({
    String? lastMessageRole,
    String? lastMessageText,
    int? messageCount,
  }) {
    return TimelineTalkItem(
      id: id,
      createdAt: createdAt,
      conversationId: conversationId,
      title: title,
      lastMessageRole: lastMessageRole ?? this.lastMessageRole,
      lastMessageText: lastMessageText ?? this.lastMessageText,
      messageCount: messageCount ?? this.messageCount,
    );
  }
}

class TimelineDailyItem extends TimelineItem {
  const TimelineDailyItem({
    required this.id,
    required super.createdAt,
    required this.readingDate,
    required this.title,
    required this.completed,
    required this.wordCount,
    required this.streak,
  });

  final String id;
  final DateTime readingDate;
  final String? title;
  final bool completed;
  final int wordCount;
  final int streak;
}

class TimelineQuestionItem extends TimelineItem {
  const TimelineQuestionItem({
    required this.id,
    required super.createdAt,
    required this.title,
    required this.lastText,
    required this.contextType,
  });

  final String id;
  final String title;
  final String lastText;
  final String? contextType;
}

class TimelinePage {
  const TimelinePage({required this.items, required this.nextCursor});

  final List<TimelineItem> items;
  final String? nextCursor;
}
