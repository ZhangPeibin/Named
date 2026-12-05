class DiscoveryCandidate {
  const DiscoveryCandidate({
    required this.id,
    required this.labelEn,
    required this.labelZh,
    required this.confidence,
    required this.reason,
    required this.selected,
  });

  final String id;
  final String labelEn;
  final String labelZh;
  final double confidence;
  final String reason;
  final bool selected;
}

class WordSense {
  const WordSense({
    required this.definitionEn,
    required this.definitionZh,
    required this.exampleEn,
    required this.exampleZh,
  });

  final String definitionEn;
  final String definitionZh;
  final String exampleEn;
  final String exampleZh;
}

class WordChunk {
  const WordChunk({
    required this.phrase,
    required this.meaningZh,
    required this.exampleEn,
  });

  final String phrase;
  final String meaningZh;
  final String exampleEn;
}

class VarietyNote {
  const VarietyNote({
    required this.kind,
    required this.descriptionZh,
    required this.us,
    required this.uk,
    required this.exampleEn,
  });

  final String kind;
  final String descriptionZh;
  final String? us;
  final String? uk;
  final String? exampleEn;
}

class SceneExtension {
  const SceneExtension({
    required this.labelEn,
    required this.labelZh,
    required this.relationship,
  });

  final String labelEn;
  final String labelZh;
  final String relationship;
}

class DiscoveredWord {
  const DiscoveredWord({
    required this.spelling,
    required this.ipa,
    required this.pos,
    required this.senses,
    required this.grammar,
    required this.related,
    required this.chunks,
    required this.varietyNotes,
    required this.sceneExtensions,
  });

  final String spelling;
  final Map<String, String> ipa;
  final List<String> pos;
  final List<WordSense> senses;
  final String grammar;
  final List<String> related;
  final List<WordChunk> chunks;
  final List<VarietyNote> varietyNotes;
  final List<SceneExtension> sceneExtensions;

  WordSense? get primarySense => senses.isEmpty ? null : senses.first;
}

enum WordAudioAccent { us, uk }

const defaultWordAudioAccent = WordAudioAccent.uk;

class SceneChunk {
  const SceneChunk({
    required this.phrase,
    required this.meaningNative,
    required this.exampleEn,
  });

  final String phrase;
  final String meaningNative;
  final String? exampleEn;
}

class SceneCorrection {
  const SceneCorrection({
    required this.original,
    required this.suggestion,
    required this.note,
  });

  final String original;
  final String suggestion;
  final String note;
}

class ScenePayload {
  const ScenePayload({
    required this.naturalEnglish,
    required this.keyChunks,
    required this.keyWords,
    required this.correction,
  });

  final String naturalEnglish;
  final List<SceneChunk> keyChunks;
  final List<String> keyWords;
  final SceneCorrection? correction;
}

class SceneAudio {
  const SceneAudio({required this.url, required this.status});

  final String? url;
  final String status;

  bool get isReady => status == 'ready' && url != null && url!.isNotEmpty;
}

class WordAudio {
  const WordAudio({required this.usUrl, required this.ukUrl});

  final String? usUrl;
  final String? ukUrl;

  String? get preferredUrl => urlFor(defaultWordAudioAccent);
  bool get hasAudio => preferredUrl != null;

  String? urlFor(WordAudioAccent accent) {
    return switch (accent) {
      WordAudioAccent.us => usUrl ?? ukUrl,
      WordAudioAccent.uk => ukUrl ?? usUrl,
    };
  }
}

class Discovery {
  const Discovery({
    required this.id,
    required this.inputText,
    required this.context,
    required this.inputLanguage,
    required this.status,
    required this.focusKind,
    required this.wordId,
    required this.candidates,
    required this.word,
    required this.scene,
    required this.audio,
    required this.sceneAudio,
    required this.needsConfirmation,
    required this.warnings,
    this.imageUrl,
  });

  final String id;
  final String? inputText;
  final String? context;
  final String? inputLanguage;
  final String status;
  final String? focusKind;
  final String? wordId;
  final List<DiscoveryCandidate> candidates;
  final DiscoveredWord? word;
  final ScenePayload? scene;
  final WordAudio? audio;
  final SceneAudio? sceneAudio;
  final bool needsConfirmation;
  final List<String> warnings;
  final String? imageUrl;

  bool get isReady => status == 'ready';
  bool get isScene => focusKind == 'scene';
}

class DiscoveryStreamEvent {
  const DiscoveryStreamEvent({
    required this.type,
    this.kind,
    this.labelEn,
    this.labelZh,
    this.confidence,
    this.discovery,
    this.code,
    this.message,
  });

  final String type;
  final String? kind;
  final String? labelEn;
  final String? labelZh;
  final double? confidence;
  final Discovery? discovery;
  final String? code;
  final String? message;
}
