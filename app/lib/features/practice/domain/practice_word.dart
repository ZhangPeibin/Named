import '../../discover/domain/discover.dart';

class PracticeWord {
  const PracticeWord({
    required this.id,
    required this.label,
    required this.word,
    required this.audio,
    required this.context,
    required this.options,
    required this.practiceCount,
  });

  final String id;
  final String label;
  final DiscoveredWord? word;
  final WordAudio? audio;
  final String? context;
  final List<String> options;
  final int practiceCount;
}

class PracticeReply {
  const PracticeReply({
    required this.reply,
    required this.recast,
    this.nativeReply,
    this.nativeRecast,
  });

  final String reply;
  final String? recast;
  final String? nativeReply;
  final String? nativeRecast;
}

class PracticeTurn {
  const PracticeTurn({required this.role, required this.text});

  final String role;
  final String text;

  Map<String, String> toJson() => {'role': role, 'text': text};
}

class PracticeStreamEvent {
  const PracticeStreamEvent({
    required this.type,
    this.text,
    this.reply,
    this.code,
    this.message,
  });

  final String type;
  final String? text;
  final PracticeReply? reply;
  final String? code;
  final String? message;
}
