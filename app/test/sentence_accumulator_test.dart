import 'package:flutter_test/flutter_test.dart';
import 'package:named/features/talk/domain/sentence_accumulator.dart';

void main() {
  test('emits complete sentences as deltas arrive', () {
    final accumulator = SentenceAccumulator();

    expect(accumulator.add('Hello there. How are'), ['Hello there.']);
    expect(accumulator.add(' you? I am fine.'), ['How are you?', 'I am fine.']);
    expect(accumulator.flush(), isEmpty);
  });

  test('flushes trailing text without punctuation', () {
    final accumulator = SentenceAccumulator();

    expect(accumulator.add('Hello there'), isEmpty);
    expect(accumulator.flush(), ['Hello there']);
  });

  test('handles Chinese sentence punctuation', () {
    final accumulator = SentenceAccumulator();

    expect(accumulator.add('你好。今天好吗？'), ['你好。', '今天好吗？']);
    expect(accumulator.flush(), isEmpty);
  });
}
