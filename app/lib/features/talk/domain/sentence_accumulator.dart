class SentenceAccumulator {
  final StringBuffer _buffer = StringBuffer();
  static final RegExp _boundary = RegExp(r'([.!?](?=\s|$)|[。！？])');

  List<String> add(String delta) {
    _buffer.write(delta);
    final text = _buffer.toString();
    final completed = <String>[];
    var start = 0;
    for (final match in _boundary.allMatches(text)) {
      final sentence = text.substring(start, match.end).trim();
      if (sentence.isNotEmpty) {
        completed.add(sentence);
      }
      start = match.end;
    }
    if (start > 0) {
      _buffer
        ..clear()
        ..write(text.substring(start).trimLeft());
    }
    return completed;
  }

  List<String> flush() {
    final rest = _buffer.toString().trim();
    _buffer.clear();
    if (rest.isEmpty) {
      return const [];
    }
    return [rest];
  }
}
