export '../../../../core/speech/speech_audio.dart'
    show PronunciationAccent, PronunciationAudio, defaultPronunciationAccent;

class MessageCorrection {
  const MessageCorrection({
    required this.original,
    required this.suggestion,
    required this.note,
  });

  final String original;
  final String suggestion;
  final String note;
}

class MessageAnnotation {
  const MessageAnnotation({
    required this.text,
    required this.kind,
    required this.meaningZh,
    this.partOfSpeech,
    this.grammar,
    this.ipa,
    this.syllables,
    this.vowels = const [],
    this.consonants = const [],
    this.phonics,
  });

  final String text;
  final String kind;
  final String meaningZh;
  final String? partOfSpeech;
  final String? grammar;
  final String? ipa;
  final String? syllables;
  final List<String> vowels;
  final List<String> consonants;
  final String? phonics;

  bool get isWord => kind == 'word';
  bool get isExpression => kind == 'expression';
  bool get isGrammar => kind == 'grammar';
}

class TalkAudio {
  const TalkAudio({required this.url, required this.status});

  final String? url;
  final String status;

  bool get isReady => status == 'ready' && url != null && url!.isNotEmpty;
}

class TalkMessage {
  const TalkMessage({
    required this.id,
    required this.role,
    required this.text,
    required this.corrections,
    required this.annotations,
    this.nativeText,
    this.englishText,
    this.audio,
  });

  final String id;
  final String role;
  final String text;
  final String? nativeText;
  final String? englishText;
  final List<MessageCorrection> corrections;
  final List<MessageAnnotation> annotations;
  final TalkAudio? audio;

  bool get isUser => role == 'user';

  TalkMessage copyWith({
    String? text,
    String? nativeText,
    String? englishText,
    List<MessageCorrection>? corrections,
    List<MessageAnnotation>? annotations,
    TalkAudio? audio,
  }) {
    return TalkMessage(
      id: id,
      role: role,
      text: text ?? this.text,
      nativeText: nativeText ?? this.nativeText,
      englishText: englishText ?? this.englishText,
      corrections: corrections ?? this.corrections,
      annotations: annotations ?? this.annotations,
      audio: audio ?? this.audio,
    );
  }
}

class HelpSuggestion {
  const HelpSuggestion({
    required this.naturalEnglish,
    required this.note,
    required this.alternatives,
    required this.audio,
  });

  final String naturalEnglish;
  final String? note;
  final List<String> alternatives;
  final TalkAudio? audio;
}

class Conversation {
  const Conversation({
    required this.id,
    required this.title,
    required this.focusType,
    required this.focusId,
    required this.status,
    required this.messages,
    this.useMemory = true,
  });

  final String id;
  final String title;
  final String focusType;
  final String focusId;
  final String status;
  final bool useMemory;
  final List<TalkMessage> messages;
}
