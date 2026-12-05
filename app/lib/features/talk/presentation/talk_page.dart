import 'dart:async';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:record/record.dart';

import '../../../app/router/app_router.dart';
import '../../../app/theme/app_colors.dart';
import '../../../app/theme/app_spacing.dart';
import '../../../app/theme/app_text_styles.dart';
import '../../../core/audio/audio_playback_controller.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/speech/speech_audio_button.dart';
import '../../../core/speech/speech_providers.dart';
import '../../../core/widgets/app_bottom_sheet.dart';
import '../../../core/widgets/app_button.dart';
import '../../../core/widgets/app_error_view.dart';
import '../../../core/widgets/app_line_icon.dart';
import '../../../core/widgets/app_scaffold.dart';
import '../../../core/widgets/audio_control.dart';
import '../../../i18n/strings.g.dart';
import '../../companion/presentation/widgets/companion_talk_gate.dart';
import '../../companion/providers/companion_providers.dart';
import '../../question/presentation/ask_launcher.dart';
import '../../sentence/presentation/sentence_detail_sheet.dart';
import '../../words/presentation/word_lookup_sheet.dart';
import '../../words/providers/words_providers.dart';
import '../domain/sentence_accumulator.dart';
import '../domain/talk.dart';
import '../providers/talk_providers.dart';
import 'widgets/help_sheet.dart';
import 'widgets/talk_avatar.dart';

class TalkPage extends ConsumerStatefulWidget {
  const TalkPage({super.key, required this.conversationId, this.title});

  final String conversationId;
  final String? title;

  @override
  ConsumerState<TalkPage> createState() => _TalkPageState();
}

class _TalkPageState extends ConsumerState<TalkPage> {
  final _controller = TextEditingController();
  final _composerFocusNode = FocusNode();
  final _scrollController = ScrollController();
  List<TalkMessage> _messages = const [];
  String? _title;
  String? _focusType;
  bool _useMemory = true;
  String? _error;
  bool _isLoading = true;
  bool _isSending = false;
  bool _isOpening = false;
  bool _didRequestOpener = false;
  TalkMessage? _pendingMessage;
  TalkMessage? _streamingAssistant;
  SentenceAccumulator? _sentenceAccumulator;
  final List<_SentenceClip> _sentenceQueue = [];
  String? _sentencePlayingId;
  bool _usedSentenceAudio = false;
  int _sentenceIndex = 0;
  final _visibleNativeMessageIds = <String>{};
  final _unlockedNativeMessageIds = <String>{};
  StreamSubscription<String>? _audioCompletionSub;
  AudioRecorder? _recorder;
  String? _recordingPath;
  var _isRecording = false;
  var _isTranscribing = false;

  @override
  void initState() {
    super.initState();
    _audioCompletionSub = ref
        .read(audioPlaybackControllerProvider.notifier)
        .completions
        .listen(_handleAudioCompleted);
    unawaited(_load());
  }

  @override
  void dispose() {
    unawaited(_audioCompletionSub?.cancel());
    _controller.dispose();
    _composerFocusNode.dispose();
    _scrollController.dispose();
    final recordingPath = _recordingPath;
    if (recordingPath != null) {
      unawaited(_deleteFileQuietly(recordingPath));
    }
    unawaited(_recorder?.dispose());
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final conversation = await ref
          .read(talkRepositoryProvider)
          .fetch(widget.conversationId);
      if (mounted) {
        setState(() {
          _title = conversation.title;
          _focusType = conversation.focusType;
          _useMemory = conversation.useMemory;
          _messages = conversation.messages;
          _unlockedNativeMessageIds.addAll(
            conversation.messages.map((message) => message.id),
          );
          _isLoading = false;
        });
        _scrollToBottom(animate: false);
        if (conversation.messages.isEmpty &&
            ref.read(companionProvider).value?.isNamed == true) {
          unawaited(_openConversation());
        }
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _error = error.message;
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _openConversation() async {
    if (_didRequestOpener || _messages.isNotEmpty || _isOpening) {
      return;
    }
    _didRequestOpener = true;
    final fallback = context.t.talk.openerFallback;
    setState(() => _isOpening = true);
    try {
      final message = await ref
          .read(talkRepositoryProvider)
          .openConversation(widget.conversationId);
      if (!mounted) {
        return;
      }
      setState(() {
        _messages = [message];
        _unlockedNativeMessageIds.add(message.id);
        _isOpening = false;
      });
      _scrollToBottom(animate: true);
      if (message.audio?.isReady == true) {
        unawaited(
          ref
              .read(audioPlaybackControllerProvider.notifier)
              .play(
                'talk.opener.${message.id}',
                () async => message.audio?.url,
              ),
        );
      } else if (message.audio?.status == 'pending') {
        unawaited(_pollMessageAudio(message, prefix: 'talk.opener.'));
      }
    } on ApiException {
      if (!mounted) {
        return;
      }
      setState(() {
        _isOpening = false;
        _messages = [
          TalkMessage(
            id: 'opener-fallback',
            role: 'assistant',
            text: fallback,
            corrections: const [],
            annotations: const [],
          ),
        ];
      });
    }
  }

  Future<void> _pollMessageAudio(
    TalkMessage message, {
    String prefix = 'talk.msg.',
  }) async {
    for (var attempt = 0; attempt < 30; attempt++) {
      await Future<void>.delayed(const Duration(milliseconds: 500));
      if (!mounted) {
        return;
      }
      try {
        final audio = await ref
            .read(talkRepositoryProvider)
            .fetchMessageAudio(
              conversationId: widget.conversationId,
              messageId: message.id,
            );
        if (!mounted) {
          return;
        }
        if (audio.isReady) {
          setState(() {
            _messages = _messages
                .map(
                  (item) => item.id == message.id
                      ? item.copyWith(audio: audio)
                      : item,
                )
                .toList();
          });
          unawaited(
            ref
                .read(audioPlaybackControllerProvider.notifier)
                .play('$prefix${message.id}', () async => audio.url),
          );
          return;
        }
        if (audio.status == 'unavailable') {
          return;
        }
      } on ApiException {
        return;
      }
    }
  }

  void _goBack() {
    final navigator = Navigator.of(context);
    if (navigator.canPop()) {
      unawaited(navigator.maybePop());
    } else {
      context.go(AppRoutePaths.timeline);
    }
  }

  Future<void> _toggleMemory() async {
    final next = !_useMemory;
    setState(() => _useMemory = next);
    try {
      final conversation = await ref
          .read(talkRepositoryProvider)
          .setUseMemory(conversationId: widget.conversationId, useMemory: next);
      if (mounted) {
        setState(() => _useMemory = conversation.useMemory);
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() => _useMemory = !next);
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  Future<void> _send() async {
    final text = _controller.text.trim();
    if (text.isEmpty || _isSending || _isOpening) {
      return;
    }

    _composerFocusNode.unfocus();
    final clientMessageId = DateTime.now().microsecondsSinceEpoch.toString();
    final pending = TalkMessage(
      id: 'pending-$clientMessageId',
      role: 'user',
      text: text,
      corrections: const [],
      annotations: const [],
    );
    final streamingId = 'streaming-$clientMessageId';
    _sentenceAccumulator = SentenceAccumulator();
    _sentenceQueue.clear();
    _sentencePlayingId = null;
    _usedSentenceAudio = false;
    _sentenceIndex = 0;
    setState(() {
      _error = null;
      _isSending = true;
      _pendingMessage = pending;
      _streamingAssistant = TalkMessage(
        id: streamingId,
        role: 'assistant',
        text: '',
        corrections: const [],
        annotations: const [],
      );
      _controller.clear();
    });
    _scrollToBottom();
    var receivedDelta = false;

    try {
      final stream = ref
          .read(talkRepositoryProvider)
          .streamMessage(
            conversationId: widget.conversationId,
            text: text,
            clientMessageId: clientMessageId,
          );
      var saved = false;
      await for (final event in stream) {
        if (!mounted) {
          return;
        }
        switch (event.type) {
          case 'delta':
            final delta = event.text ?? '';
            if (delta.isEmpty) {
              continue;
            }
            receivedDelta = true;
            setState(() {
              final current = _streamingAssistant;
              if (current != null) {
                _streamingAssistant = current.copyWith(
                  text: '${current.text}$delta',
                );
              }
            });
            final sentences = _sentenceAccumulator?.add(delta) ?? const [];
            for (final sentence in sentences) {
              _sentenceQueue.add(
                _SentenceClip(
                  id: 'talk.sentence.$streamingId.${_sentenceIndex++}',
                  text: sentence,
                ),
              );
              _usedSentenceAudio = true;
            }
            if (sentences.isNotEmpty) {
              unawaited(_playNextSentence());
            }
            _scrollToBottom();
            break;
          case 'final':
            final turn = event.turn;
            if (turn == null) {
              continue;
            }
            final trailing = _sentenceAccumulator?.flush() ?? const [];
            for (final sentence in trailing) {
              _sentenceQueue.add(
                _SentenceClip(
                  id: 'talk.sentence.$streamingId.${_sentenceIndex++}',
                  text: sentence,
                ),
              );
              _usedSentenceAudio = true;
            }
            _sentenceAccumulator = null;
            if (trailing.isNotEmpty) {
              unawaited(_playNextSentence());
            }
            setState(() {
              _messages = [
                ..._messages,
                turn.userMessage,
                turn.assistantMessage,
              ];
              _pendingMessage = null;
              _streamingAssistant = null;
              if (_usedSentenceAudio) {
                _unlockedNativeMessageIds.add(turn.assistantMessage.id);
              }
            });
            _scrollToBottom();
            if (!_usedSentenceAudio) {
              _afterAssistantMessage(turn.assistantMessage);
            }
            if (turn.companionName != null) {
              ref.invalidate(companionProvider);
            }
            saved = true;
            break;
          case 'error':
            throw ApiException(
              type: ApiExceptionType.badResponse,
              message: event.message ?? 'The conversation stream failed.',
            );
        }
      }
      if (!saved) {
        throw const ApiException(
          type: ApiExceptionType.badResponse,
          message: 'The conversation stream ended before the reply was saved.',
        );
      }
    } on ApiException catch (error) {
      if (!receivedDelta &&
          (error.statusCode == 404 || error.statusCode == 405)) {
        await _sendRest(text, clientMessageId);
        return;
      }
      if (mounted) {
        _sentenceAccumulator = null;
        _sentenceQueue.clear();
        _sentencePlayingId = null;
        setState(() {
          _pendingMessage = null;
          _streamingAssistant = null;
          _controller.text = text;
          _controller.selection = TextSelection.collapsed(offset: text.length);
          _error = error.message;
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isSending = false);
      }
    }
  }

  Future<void> _playNextSentence() async {
    if (!mounted || _sentencePlayingId != null || _sentenceQueue.isEmpty) {
      return;
    }
    final clip = _sentenceQueue.removeAt(0);
    _sentencePlayingId = clip.id;
    try {
      final speech = await ref
          .read(speechRepositoryProvider)
          .synthesize(clip.text);
      if (!mounted || _sentencePlayingId != clip.id) {
        return;
      }
      final url = speech.url;
      if (url == null || url.isEmpty) {
        _sentencePlayingId = null;
        unawaited(_playNextSentence());
        return;
      }
      await ref
          .read(audioPlaybackControllerProvider.notifier)
          .play(clip.id, () async => url);
    } on ApiException {
      if (mounted && _sentencePlayingId == clip.id) {
        _sentencePlayingId = null;
        unawaited(_playNextSentence());
      }
    }
  }

  Future<void> _sendRest(String text, String clientMessageId) async {
    try {
      final turn = await ref
          .read(talkRepositoryProvider)
          .sendMessage(
            conversationId: widget.conversationId,
            text: text,
            clientMessageId: clientMessageId,
          );
      if (!mounted) {
        return;
      }
      final assistant = turn.assistantMessage;
      setState(() {
        _messages = [..._messages, turn.userMessage, assistant];
        _pendingMessage = null;
        _streamingAssistant = null;
      });
      _scrollToBottom();
      _afterAssistantMessage(assistant);
      if (turn.companionName != null) {
        ref.invalidate(companionProvider);
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _pendingMessage = null;
          _streamingAssistant = null;
          _controller.text = text;
          _controller.selection = TextSelection.collapsed(offset: text.length);
          _error = error.message;
        });
      }
    }
  }

  void _afterAssistantMessage(TalkMessage assistant) {
    if (assistant.audio?.isReady == true) {
      unawaited(
        ref
            .read(audioPlaybackControllerProvider.notifier)
            .play('talk.msg.${assistant.id}', () async => assistant.audio?.url),
      );
    } else if (assistant.audio?.status == 'pending') {
      unawaited(_pollMessageAudio(assistant));
    }
  }

  void _useSuggestion(String suggestion) {
    _controller.text = suggestion;
    _controller.selection = TextSelection.collapsed(offset: suggestion.length);
    _composerFocusNode.requestFocus();
    setState(() => _error = null);
  }

  Future<void> _openHelp() async {
    final suggestion = await showAppBottomSheet<HelpSuggestion>(
      context: context,
      builder: (context) => HelpSheet(
        conversationId: widget.conversationId,
        initialText: _controller.text.trim(),
      ),
    );
    if (!mounted || suggestion == null) {
      return;
    }
    _useSuggestion(suggestion.naturalEnglish);
  }

  Future<void> _showAnnotation(
    MessageAnnotation annotation,
    String sentence,
  ) async {
    await showAppBottomSheet<void>(
      context: context,
      builder: (context) => _AnnotationSheet(
        annotation: annotation,
        onAddToWords: annotation.isWord
            ? () => _addToWords(annotation, sentence)
            : null,
      ),
    );
  }

  Future<void> _addToWords(
    MessageAnnotation annotation,
    String sentence,
  ) async {
    await ref
        .read(wordsRepositoryProvider)
        .saveFromTalk(
          label: annotation.text,
          meaningZh: annotation.meaningZh,
          partOfSpeech: annotation.partOfSpeech,
          grammar: annotation.grammar,
          exampleEn: sentence,
          ipa: annotation.ipa,
          syllables: annotation.syllables,
          vowels: annotation.vowels,
          consonants: annotation.consonants,
          phonics: annotation.phonics,
        );
    ref.invalidate(wordShelfProvider);
    if (mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(context.t.talk.addedToWords)));
    }
  }

  Future<void> _toggleRecording() async {
    if (_isSending || _isTranscribing) {
      return;
    }
    final recorder = _recorder ??= AudioRecorder();
    if (_isRecording) {
      await _stopRecording(recorder);
      return;
    }
    if (!await recorder.hasPermission()) {
      if (mounted) {
        setState(() => _error = context.t.talk.microphoneDenied);
      }
      return;
    }
    final path =
        '${Directory.systemTemp.path}/named-voice-${DateTime.now().microsecondsSinceEpoch}.wav';
    try {
      await recorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 16000,
          numChannels: 1,
          bitRate: 256000,
        ),
        path: path,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _isRecording = true;
        _recordingPath = path;
        _error = null;
      });
    } catch (_) {
      if (mounted) {
        setState(() => _error = context.t.talk.audioUnavailable);
      }
    }
  }

  Future<void> _stopRecording(AudioRecorder recorder) async {
    if (!_isRecording) {
      return;
    }
    setState(() {
      _isRecording = false;
      _isTranscribing = true;
    });

    final expectedPath = _recordingPath;
    _recordingPath = null;
    try {
      final path = await recorder.stop();
      if (path == null) {
        throw StateError('Recording path missing');
      }
      final bytes = await File(path).readAsBytes();
      await File(path).delete();
      final text = await ref.read(speechRepositoryProvider).transcribe(bytes);
      if (!mounted) {
        return;
      }
      if (text.trim().isEmpty) {
        setState(() => _isTranscribing = false);
        return;
      }
      _controller.text = text;
      _controller.selection = TextSelection.collapsed(offset: text.length);
      setState(() {
        _isTranscribing = false;
        _error = null;
      });
      await _send();
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _isTranscribing = false;
          _error = error.code == 'no_speech' ? null : error.message;
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          _isTranscribing = false;
          _error = context.t.talk.audioUnavailable;
        });
      }
    } finally {
      if (expectedPath != null) {
        await _deleteFileQuietly(expectedPath);
      }
    }
  }

  Future<void> _deleteFileQuietly(String path) async {
    try {
      await File(path).delete();
    } catch (_) {
      // Best-effort cleanup of the temporary recording.
    }
  }

  void _handleAudioCompleted(String id) {
    const sentencePrefix = 'talk.sentence.';
    if (id.startsWith(sentencePrefix)) {
      if (mounted) {
        setState(() => _sentencePlayingId = null);
      }
      unawaited(_playNextSentence());
      return;
    }
    const prefix = 'talk.msg.';
    if (!id.startsWith(prefix)) {
      return;
    }
    final messageId = id.substring(prefix.length);
    if (mounted) {
      setState(() => _unlockedNativeMessageIds.add(messageId));
    }
  }

  bool _isNativeUnlocked(TalkMessage message) {
    final audio = message.audio;
    if (audio == null || !audio.isReady) {
      return true;
    }
    return _unlockedNativeMessageIds.contains(message.id);
  }

  void _scrollToBottom({
    bool animate = true,
    int attempt = 0,
    double? previousMax,
  }) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) {
        return;
      }
      if (!_scrollController.hasClients) {
        if (attempt < 12) {
          _scheduleScrollToBottom(
            animate: animate,
            attempt: attempt + 1,
            previousMax: previousMax,
          );
        }
        return;
      }

      final position = _scrollController.position;
      final target = position.maxScrollExtent;
      if (animate && attempt == 0) {
        unawaited(
          _scrollController.animateTo(
            target,
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOutCubic,
          ),
        );
      } else {
        position.jumpTo(target);
      }

      if (attempt < 10 && (previousMax == null || target != previousMax)) {
        _scheduleScrollToBottom(
          animate: animate,
          attempt: attempt + 1,
          previousMax: target,
        );
      }
    });
  }

  void _scheduleScrollToBottom({
    required bool animate,
    required int attempt,
    double? previousMax,
  }) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) {
        return;
      }
      _scrollToBottom(
        animate: animate,
        attempt: attempt,
        previousMax: previousMax,
      );
    });
    WidgetsBinding.instance.scheduleFrame();
  }

  @override
  Widget build(BuildContext context) {
    final t = context.t.talk;
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final title = _title ?? widget.title ?? t.titleFallback;
    final streaming = _streamingAssistant;
    final visibleMessages = <TalkMessage>[
      ..._messages,
      ?_pendingMessage,
      if (streaming != null && streaming.text.isNotEmpty) streaming,
    ];
    final showTyping =
        (_isSending && (streaming == null || streaming.text.isEmpty)) ||
        _isOpening;
    final companion = ref.watch(companionProvider).value;
    final companionUnnamed = companion?.isNamed == false;
    final companionName = companion?.isNamed == true
        ? companion!.name!
        : context.t.companion.title;
    ref.listen(companionProvider, (previous, next) {
      if (next.value?.isNamed == true && _messages.isEmpty) {
        unawaited(_openConversation());
      }
    });

    return AppScaffold(
      title: '',
      showAppBar: false,
      centerBody: false,
      padding: EdgeInsets.zero,
      body: Column(
        children: [
          _TalkHeader(
            title: title,
            companionName: companionName,
            isTyping: showTyping,
            useMemory: _useMemory,
            onToggleMemory: () => unawaited(_toggleMemory()),
            onBack: _goBack,
          ),
          Expanded(
            child: companionUnnamed
                ? const CompanionTalkGate()
                : _isLoading
                ? const Center(child: CircularProgressIndicator())
                : _error != null && _messages.isEmpty
                ? Center(
                    child: AppErrorView(
                      title: title,
                      message: _error!,
                      onRetry: _load,
                    ),
                  )
                : visibleMessages.isEmpty && !showTyping
                ? Center(
                    child: Text(
                      _focusType == 'scene' ? t.emptyScene : t.empty,
                      textAlign: TextAlign.center,
                      style: textTheme.bodyLarge?.copyWith(
                        color: palette.muted,
                      ),
                    ),
                  )
                : ListView.separated(
                    key: const Key('talk.list'),
                    controller: _scrollController,
                    padding: const EdgeInsets.fromLTRB(
                      AppSpacing.pageHorizontalPadding,
                      AppSpacing.s16,
                      AppSpacing.pageHorizontalPadding,
                      AppSpacing.s16,
                    ),
                    itemCount: visibleMessages.length + (showTyping ? 1 : 0),
                    separatorBuilder: (context, index) =>
                        const SizedBox(height: AppSpacing.s12),
                    itemBuilder: (context, index) {
                      if (index == visibleMessages.length) {
                        return _TypingMessage(
                          typingLabel: t.typing(name: companionName),
                        );
                      }
                      final message = visibleMessages[index];
                      return _MessageBubble(
                        message: message,
                        showNative: _visibleNativeMessageIds.contains(
                          message.id,
                        ),
                        nativeUnlocked: _isNativeUnlocked(message),
                        onToggleNative: () {
                          final show = !_visibleNativeMessageIds.contains(
                            message.id,
                          );
                          setState(() {
                            if (show) {
                              _visibleNativeMessageIds.add(message.id);
                            } else {
                              _visibleNativeMessageIds.remove(message.id);
                            }
                          });
                        },
                        onUseSuggestion: _useSuggestion,
                        onAnnotationTap: _showAnnotation,
                      );
                    },
                  ),
          ),
          if (!companionUnnamed)
            SafeArea(
              top: false,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (_error != null && _messages.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(
                        AppSpacing.pageHorizontalPadding,
                        AppSpacing.s8,
                        AppSpacing.pageHorizontalPadding,
                        0,
                      ),
                      child: Text(
                        _error!,
                        style: textTheme.bodySmall?.copyWith(
                          color: palette.error,
                        ),
                      ),
                    ),
                  _TalkComposer(
                    controller: _controller,
                    focusNode: _composerFocusNode,
                    hintText: _isRecording
                        ? t.listening
                        : _isTranscribing
                        ? t.transcribing
                        : t.inputHint,
                    sendTooltip: t.send,
                    helpTooltip: t.helpMeSayIt,
                    isSending: _isSending || _isOpening,
                    isRecording: _isRecording,
                    isTranscribing: _isTranscribing,
                    onToggleRecording: _toggleRecording,
                    onSend: _send,
                    onOpenHelp: _openHelp,
                    onChanged: (_) => setState(() => _error = null),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

bool _isWordSelection(String text) {
  final value = text.trim();
  if (RegExp(r'^[A-Za-z][A-Za-z\x27-]*$').hasMatch(value)) {
    return true;
  }
  final hasChinese = RegExp(r'[\u4e00-\u9fff]').hasMatch(value);
  final hasPunctuation = RegExp(r'[，。！？；：,.!?;:]').hasMatch(value);
  return hasChinese && value.runes.length <= 4 && !hasPunctuation;
}

class _InlineMessageText extends StatefulWidget {
  const _InlineMessageText({
    required this.message,
    required this.style,
    required this.onAnnotationTap,
  });

  final TalkMessage message;
  final TextStyle? style;
  final void Function(MessageAnnotation, String) onAnnotationTap;

  @override
  State<_InlineMessageText> createState() => _InlineMessageTextState();
}

class _InlineMessageTextState extends State<_InlineMessageText> {
  final _recognizers = <TapGestureRecognizer>[];
  var _selectedText = '';

  @override
  void didUpdateWidget(covariant _InlineMessageText oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.message.id != widget.message.id ||
        oldWidget.message.text != widget.message.text ||
        oldWidget.message.annotations != widget.message.annotations) {
      _disposeRecognizers();
    }
  }

  @override
  void dispose() {
    _disposeRecognizers();
    super.dispose();
  }

  void _disposeRecognizers() {
    for (final recognizer in _recognizers) {
      recognizer.dispose();
    }
    _recognizers.clear();
  }

  List<InlineSpan> _spans(BuildContext context) {
    _disposeRecognizers();
    final message = widget.message;
    final matches = <_AnnotationMatch>[];
    for (final annotation in message.annotations) {
      if (annotation.text.trim().isEmpty) {
        continue;
      }
      final index = message.text.indexOf(annotation.text);
      if (index >= 0) {
        matches.add(_AnnotationMatch(index: index, annotation: annotation));
      }
    }
    if (matches.isEmpty) {
      return [TextSpan(text: message.text)];
    }
    matches.sort((a, b) => a.index.compareTo(b.index));
    final annotationStyle =
        (widget.style ?? Theme.of(context).textTheme.bodyLarge)?.copyWith(
          color: context.appPalette.accent,
          fontWeight: FontWeight.w600,
        );
    final spans = <InlineSpan>[];
    var cursor = 0;
    for (final match in matches) {
      if (match.index < cursor) {
        continue;
      }
      if (match.index > cursor) {
        spans.add(TextSpan(text: message.text.substring(cursor, match.index)));
      }
      final recognizer = TapGestureRecognizer()
        ..onTap = () => widget.onAnnotationTap(match.annotation, message.text);
      _recognizers.add(recognizer);
      spans.add(
        TextSpan(
          text: match.annotation.text,
          style: annotationStyle,
          recognizer: recognizer,
        ),
      );
      cursor = match.index + match.annotation.text.length;
    }
    if (cursor < message.text.length) {
      spans.add(TextSpan(text: message.text.substring(cursor)));
    }
    return spans;
  }

  @override
  Widget build(BuildContext context) {
    final t = context.t.talk;
    return SelectionArea(
      onSelectionChanged: (content) {
        _selectedText = content?.plainText.trim() ?? '';
      },
      contextMenuBuilder: (context, selectableRegionState) {
        final selected = _selectedText;
        return AdaptiveTextSelectionToolbar.buttonItems(
          anchors: selectableRegionState.contextMenuAnchors,
          buttonItems: [
            ContextMenuButtonItem(
              type: ContextMenuButtonType.copy,
              onPressed: () {
                if (selected.isNotEmpty) {
                  unawaited(Clipboard.setData(ClipboardData(text: selected)));
                }
                selectableRegionState.hideToolbar();
              },
            ),
            if (selected.isNotEmpty)
              ContextMenuButtonItem(
                type: ContextMenuButtonType.custom,
                label: _isWordSelection(selected)
                    ? context.t.timeline.wordDetails
                    : t.sentenceDetails,
                onPressed: () {
                  selectableRegionState.hideToolbar();
                  if (_isWordSelection(selected)) {
                    unawaited(showWordLookupSheet(this.context, selected));
                  } else {
                    unawaited(showSentenceDetailSheet(this.context, selected));
                  }
                },
              ),
            if (selected.isNotEmpty)
              ContextMenuButtonItem(
                type: ContextMenuButtonType.custom,
                label: context.t.ask.title,
                onPressed: () {
                  selectableRegionState.hideToolbar();
                  unawaited(
                    openAsk(
                      this.context,
                      type: 'talk',
                      ref: widget.message.id,
                      quote: selected,
                      suggestedQuestion: _isWordSelection(selected)
                          ? 'What does "$selected" mean here?'
                          : 'Explain this sentence simply.',
                    ),
                  );
                },
              ),
          ],
        );
      },
      child: Text.rich(
        TextSpan(style: widget.style, children: _spans(context)),
      ),
    );
  }
}

class _AnnotationMatch {
  const _AnnotationMatch({required this.index, required this.annotation});

  final int index;
  final MessageAnnotation annotation;
}

class _AnnotationSheet extends ConsumerStatefulWidget {
  const _AnnotationSheet({required this.annotation, this.onAddToWords});

  final MessageAnnotation annotation;
  final Future<void> Function()? onAddToWords;

  @override
  ConsumerState<_AnnotationSheet> createState() => _AnnotationSheetState();
}

class _AnnotationSheetState extends ConsumerState<_AnnotationSheet> {
  var _saving = false;
  String? _error;
  PronunciationAccent _accent = defaultPronunciationAccent;
  final Map<PronunciationAccent, String> _pronunciationUrls = {};

  Future<String?> _resolvePronunciationUrl() async {
    final cached = _pronunciationUrls[_accent];
    if (cached != null) {
      return cached;
    }
    final pronunciation = await ref
        .read(speechRepositoryProvider)
        .pronounce(widget.annotation.text);
    final url = pronunciation.urlFor(_accent);
    if (url == null || url.isEmpty) {
      return null;
    }
    _pronunciationUrls[_accent] = url;
    return url;
  }

  String _title(Translations$talk$en t) {
    if (widget.annotation.isGrammar) {
      return t.grammarSheetTitle;
    }
    if (widget.annotation.isWord) {
      return t.wordSheetTitle;
    }
    return t.expressionSheetTitle;
  }

  Future<void> _save() async {
    final onAddToWords = widget.onAddToWords;
    if (onAddToWords == null || _saving) {
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await onAddToWords();
      if (mounted) {
        Navigator.of(context).pop();
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() => _error = error.message);
      }
    } catch (_) {
      if (mounted) {
        setState(() => _error = context.t.talk.addFailed);
      }
    } finally {
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  bool _hasPronunciation(MessageAnnotation annotation) {
    return annotation.ipa?.trim().isNotEmpty == true ||
        annotation.syllables?.trim().isNotEmpty == true ||
        annotation.vowels.isNotEmpty ||
        annotation.consonants.isNotEmpty ||
        annotation.phonics?.trim().isNotEmpty == true;
  }

  Widget _accentButton(
    Translations$talk$en t,
    PronunciationAccent accent,
    String label,
  ) {
    final selected = _accent == accent;
    return TextButton(
      key: Key('talk.annotationAccent.${accent.name}'),
      onPressed: () {
        if (_accent == accent) {
          return;
        }
        unawaited(
          ref
              .read(audioPlaybackControllerProvider.notifier)
              .stopIf('talk.note.${widget.annotation.text}'),
        );
        setState(() => _accent = accent);
      },
      style: TextButton.styleFrom(
        minimumSize: const Size(0, 32),
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.s10),
        foregroundColor: selected
            ? context.appPalette.onPrimary
            : context.appPalette.primary,
        backgroundColor: selected
            ? context.appPalette.primary
            : context.appPalette.surfaceMuted,
      ),
      child: Text(
        label,
        style: AppTextStyles.caption.copyWith(
          fontWeight: FontWeight.w600,
          color: selected
              ? context.appPalette.onPrimary
              : context.appPalette.primary,
        ),
      ),
    );
  }

  Widget _detailRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.s4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 72,
            child: Text(
              label,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: context.appPalette.muted),
            ),
          ),
          Expanded(
            child: Text(value, style: Theme.of(context).textTheme.bodyLarge),
          ),
        ],
      ),
    );
  }

  Widget _soundRow(String label, List<String> values) {
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.s6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 72,
            child: Text(
              label,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: context.appPalette.muted),
            ),
          ),
          Expanded(
            child: Wrap(
              spacing: AppSpacing.s4,
              runSpacing: AppSpacing.s4,
              children: [
                for (final value in values)
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: context.appPalette.warm,
                      borderRadius: BorderRadius.circular(AppRadius.pill),
                    ),
                    child: Text(
                      value,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final t = context.t.talk;
    final annotation = widget.annotation;
    final partOfSpeech = annotation.partOfSpeech?.trim();
    final grammar = annotation.grammar?.trim();

    return ConstrainedBox(
      key: const Key('talk.annotationSheet'),
      constraints: BoxConstraints(
        maxHeight: MediaQuery.sizeOf(context).height * 0.72,
      ),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              _title(t).toUpperCase(),
              style: AppTextStyles.eyebrow.copyWith(color: palette.muted),
            ),
            const SizedBox(height: AppSpacing.s8),
            Row(
              children: [
                Expanded(
                  child: Text(annotation.text, style: textTheme.displayMedium),
                ),
                AudioControl(
                  sourceId: 'talk.note.${widget.annotation.text}',
                  resolveUrl: _resolvePronunciationUrl,
                  playKey: const Key('talk.annotationAudio'),
                  speedKey: const Key('talk.annotationAudio.speed'),
                  speedTooltip: t.speed,
                  playTooltip: t.playPronunciation,
                  pauseTooltip: t.pausePronunciation,
                  errorText: t.audioUnavailable,
                ),
              ],
            ),
            if (_hasPronunciation(annotation)) ...[
              const SizedBox(height: AppSpacing.s12),
              Text(
                t.pronunciation.toUpperCase(),
                style: AppTextStyles.eyebrow.copyWith(color: palette.muted),
              ),
              const SizedBox(height: AppSpacing.s6),
              if (annotation.ipa?.trim().isNotEmpty == true)
                _detailRow(t.ipa, annotation.ipa!.trim()),
              if (annotation.syllables?.trim().isNotEmpty == true)
                _detailRow(t.syllables, annotation.syllables!.trim()),
              if (annotation.vowels.isNotEmpty)
                _soundRow(t.vowels, annotation.vowels),
              if (annotation.consonants.isNotEmpty)
                _soundRow(t.consonants, annotation.consonants),
              if (annotation.phonics?.trim().isNotEmpty == true)
                _detailRow(t.phonics, annotation.phonics!.trim()),
            ],
            const SizedBox(height: AppSpacing.s8),
            Row(
              children: [
                _accentButton(t, PronunciationAccent.us, 'US'),
                const SizedBox(width: AppSpacing.s4),
                _accentButton(t, PronunciationAccent.uk, 'UK'),
              ],
            ),
            if (partOfSpeech != null && partOfSpeech.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s6),
              Text(
                '${t.partOfSpeech}: $partOfSpeech',
                style: textTheme.bodySmall?.copyWith(color: palette.muted),
              ),
            ],
            if (grammar != null && grammar.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s12),
              Container(
                padding: const EdgeInsets.all(AppSpacing.s12),
                decoration: BoxDecoration(
                  color: palette.warm,
                  borderRadius: BorderRadius.circular(AppRadius.r12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      t.grammarPattern.toUpperCase(),
                      style: AppTextStyles.eyebrow.copyWith(
                        color: palette.muted,
                      ),
                    ),
                    const SizedBox(height: AppSpacing.s4),
                    Text(grammar, style: textTheme.bodyLarge),
                  ],
                ),
              ),
            ],
            const SizedBox(height: AppSpacing.s12),
            Text(annotation.meaningZh, style: textTheme.bodyLarge),
            if (widget.onAddToWords != null) ...[
              const SizedBox(height: AppSpacing.s16),
              SizedBox(
                width: double.infinity,
                child: AppButton(
                  key: const Key('talk.annotationAdd'),
                  label: t.addToWords,
                  icon: const AppLineIcon(AppLineGlyph.plus, size: 18),
                  isLoading: _saving,
                  onPressed: _save,
                ),
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: AppSpacing.s8),
              Text(
                _error!,
                style: textTheme.bodySmall?.copyWith(color: palette.error),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _TalkHeader extends StatelessWidget {
  const _TalkHeader({
    required this.title,
    required this.companionName,
    required this.isTyping,
    required this.useMemory,
    required this.onToggleMemory,
    required this.onBack,
  });

  final String title;
  final String companionName;
  final bool isTyping;
  final bool useMemory;
  final VoidCallback onToggleMemory;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final t = context.t.talk;

    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.s4,
        AppSpacing.s4,
        AppSpacing.s16,
        AppSpacing.s8,
      ),
      decoration: BoxDecoration(
        color: palette.canvas,
        border: Border(bottom: BorderSide(color: palette.line)),
      ),
      child: Row(
        children: [
          IconButton(
            key: const Key('talk.back'),
            onPressed: onBack,
            tooltip: MaterialLocalizations.of(context).backButtonTooltip,
            style: IconButton.styleFrom(
              minimumSize: const Size.square(40),
              maximumSize: const Size.square(40),
              padding: EdgeInsets.zero,
            ),
            icon: const AppLineIcon(AppLineGlyph.arrowLeft, size: 20),
          ),
          const SizedBox(width: AppSpacing.s4),
          const TalkAvatar(
            key: Key('talk.header.avatar'),
            isUser: false,
            size: 40,
          ),
          const SizedBox(width: AppSpacing.s10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  companionName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: AppSpacing.s2),
                Text(
                  isTyping ? t.typing(name: companionName) : title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: textTheme.bodySmall?.copyWith(color: palette.muted),
                ),
              ],
            ),
          ),
          IconButton(
            key: const Key('talk.memory'),
            onPressed: onToggleMemory,
            tooltip: useMemory
                ? '${t.memoryLabel}\n${t.memoryHint}'
                : t.memoryLabel,
            style: IconButton.styleFrom(
              minimumSize: const Size.square(40),
              maximumSize: const Size.square(40),
              padding: EdgeInsets.zero,
            ),
            icon: AppLineIcon(
              AppLineGlyph.person,
              size: 20,
              color: useMemory ? palette.primary : palette.muted,
            ),
          ),
        ],
      ),
    );
  }
}

class _TalkComposer extends StatelessWidget {
  const _TalkComposer({
    required this.controller,
    required this.focusNode,
    required this.hintText,
    required this.sendTooltip,
    required this.helpTooltip,
    required this.isSending,
    required this.isRecording,
    required this.isTranscribing,
    required this.onToggleRecording,
    required this.onSend,
    required this.onOpenHelp,
    required this.onChanged,
  });

  final TextEditingController controller;
  final FocusNode focusNode;
  final String hintText;
  final String sendTooltip;
  final String helpTooltip;
  final bool isSending;
  final bool isRecording;
  final bool isTranscribing;
  final VoidCallback onToggleRecording;
  final VoidCallback onSend;
  final VoidCallback onOpenHelp;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final t = context.t.talk;

    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageHorizontalPadding,
        AppSpacing.s8,
        AppSpacing.pageHorizontalPadding,
        AppSpacing.s12,
      ),
      decoration: BoxDecoration(
        color: palette.canvas,
        border: Border(top: BorderSide(color: palette.line)),
      ),
      child: Container(
        height: 52,
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.s6),
        decoration: BoxDecoration(
          color: palette.surface,
          borderRadius: BorderRadius.circular(AppRadius.r18),
          border: Border.all(color: palette.line),
        ),
        child: Row(
          children: [
            const SizedBox(width: AppSpacing.s6),
            SizedBox.square(
              dimension: 34,
              child: IconButton.filledTonal(
                key: const Key('talk.help'),
                onPressed: onOpenHelp,
                tooltip: helpTooltip,
                style: IconButton.styleFrom(
                  backgroundColor: palette.surfaceMuted,
                  foregroundColor: palette.primary,
                  minimumSize: const Size.square(34),
                  maximumSize: const Size.square(34),
                  padding: EdgeInsets.zero,
                ),
                icon: AppLineIcon(
                  AppLineGlyph.translate,
                  size: 18,
                  color: palette.primary,
                ),
              ),
            ),
            const SizedBox(width: AppSpacing.s4),
            Expanded(
              child: TextField(
                key: const Key('talk.input'),
                controller: controller,
                focusNode: focusNode,
                onChanged: onChanged,
                onSubmitted: (_) => onSend(),
                textInputAction: TextInputAction.send,
                textCapitalization: TextCapitalization.sentences,
                style: textTheme.bodyLarge,
                cursorColor: palette.primary,
                decoration: InputDecoration(
                  hintText: hintText,
                  hintStyle: textTheme.bodyMedium?.copyWith(
                    color: palette.muted,
                  ),
                  filled: false,
                  border: InputBorder.none,
                  enabledBorder: InputBorder.none,
                  focusedBorder: InputBorder.none,
                  errorBorder: InputBorder.none,
                  focusedErrorBorder: InputBorder.none,
                  disabledBorder: InputBorder.none,
                  contentPadding: EdgeInsets.zero,
                  isCollapsed: true,
                ),
              ),
            ),
            const SizedBox(width: AppSpacing.s4),
            SizedBox.square(
              dimension: 38,
              child: IconButton.filledTonal(
                key: const Key('talk.voice'),
                onPressed: isSending || isTranscribing
                    ? null
                    : onToggleRecording,
                tooltip: isRecording ? t.stopRecording : t.speak,
                style: IconButton.styleFrom(
                  backgroundColor: isRecording
                      ? palette.accent
                      : palette.surfaceMuted,
                  foregroundColor: isRecording
                      ? palette.onPrimary
                      : palette.primary,
                  minimumSize: const Size.square(38),
                  maximumSize: const Size.square(38),
                  padding: EdgeInsets.zero,
                ),
                icon: isTranscribing
                    ? SizedBox.square(
                        dimension: 16,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: palette.primary,
                        ),
                      )
                    : AppLineIcon(
                        isRecording ? AppLineGlyph.stop : AppLineGlyph.mic,
                        size: 20,
                        color: isRecording
                            ? palette.onPrimary
                            : palette.primary,
                      ),
              ),
            ),
            const SizedBox(width: AppSpacing.s4),
            ValueListenableBuilder<TextEditingValue>(
              valueListenable: controller,
              builder: (context, value, child) {
                final enabled =
                    value.text.trim().isNotEmpty &&
                    !isSending &&
                    !isTranscribing;
                return SizedBox.square(
                  dimension: 38,
                  child: IconButton.filled(
                    key: const Key('talk.send'),
                    onPressed: enabled ? onSend : null,
                    tooltip: sendTooltip,
                    style: IconButton.styleFrom(
                      backgroundColor: palette.primary,
                      foregroundColor: palette.onPrimary,
                      disabledBackgroundColor: palette.surfaceMuted,
                      disabledForegroundColor: palette.muted,
                      minimumSize: const Size.square(38),
                      maximumSize: const Size.square(38),
                      padding: EdgeInsets.zero,
                    ),
                    icon: isSending
                        ? SizedBox.square(
                            dimension: 16,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: palette.onPrimary,
                            ),
                          )
                        : AppLineIcon(
                            AppLineGlyph.arrowUp,
                            size: 18,
                            color: enabled ? palette.onPrimary : palette.muted,
                          ),
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.showNative,
    required this.nativeUnlocked,
    required this.onToggleNative,
    required this.onUseSuggestion,
    required this.onAnnotationTap,
  });

  final TalkMessage message;
  final bool showNative;
  final bool nativeUnlocked;
  final VoidCallback onToggleNative;
  final ValueChanged<String> onUseSuggestion;
  final void Function(MessageAnnotation, String) onAnnotationTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final t = context.t.talk;
    final isUser = message.isUser;
    final hasNative =
        nativeUnlocked &&
        message.nativeText != null &&
        message.nativeText!.trim().isNotEmpty;
    final hasEnglish =
        isUser &&
        message.englishText != null &&
        message.englishText!.trim().isNotEmpty;

    return Column(
      crossAxisAlignment: isUser
          ? CrossAxisAlignment.end
          : CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: isUser
              ? MainAxisAlignment.end
              : MainAxisAlignment.start,
          children: [
            if (!isUser) ...[
              TalkAvatar(
                key: Key('talk.avatar.${message.id}'),
                isUser: false,
                size: 32,
              ),
              const SizedBox(width: AppSpacing.s8),
            ],
            Flexible(
              child: Align(
                alignment: isUser
                    ? Alignment.centerRight
                    : Alignment.centerLeft,
                child: Container(
                  constraints: const BoxConstraints(maxWidth: 300),
                  padding: const EdgeInsets.all(AppSpacing.s14),
                  decoration: BoxDecoration(
                    color: isUser ? palette.warm : palette.surface,
                    borderRadius: BorderRadius.circular(AppRadius.r16),
                    border: isUser ? null : Border.all(color: palette.line),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _InlineMessageText(
                        message: message,
                        style: textTheme.bodyLarge,
                        onAnnotationTap: onAnnotationTap,
                      ),
                      if (hasEnglish)
                        Padding(
                          key: Key('talk.english.${message.id}'),
                          padding: const EdgeInsets.only(top: AppSpacing.s8),
                          child: Container(
                            width: double.infinity,
                            padding: const EdgeInsets.only(
                              left: AppSpacing.s10,
                            ),
                            decoration: BoxDecoration(
                              border: Border(
                                left: BorderSide(
                                  color: palette.primary,
                                  width: 2,
                                ),
                              ),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  t.englishHint.toUpperCase(),
                                  style: AppTextStyles.eyebrow.copyWith(
                                    color: palette.muted,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Expanded(
                                      child: Text(
                                        message.englishText!,
                                        style: textTheme.bodyMedium?.copyWith(
                                          color: palette.primary,
                                        ),
                                      ),
                                    ),
                                    const SizedBox(width: AppSpacing.s8),
                                    SpeechAudioButton(
                                      text: message.englishText!,
                                      sourceId: 'talk.english.${message.id}',
                                      playTooltip: t.playEnglish,
                                      pauseTooltip: t.pauseReply,
                                      speedTooltip: t.speed,
                                      errorText: t.audioUnavailable,
                                      color: palette.primary,
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                      if (hasNative)
                        AnimatedSize(
                          duration: const Duration(milliseconds: 180),
                          curve: Curves.easeOutCubic,
                          alignment: Alignment.topLeft,
                          child: showNative
                              ? Padding(
                                  key: Key('talk.native.${message.id}'),
                                  padding: const EdgeInsets.only(
                                    top: AppSpacing.s8,
                                  ),
                                  child: Container(
                                    width: double.infinity,
                                    padding: const EdgeInsets.only(
                                      left: AppSpacing.s10,
                                    ),
                                    decoration: BoxDecoration(
                                      border: Border(
                                        left: BorderSide(
                                          color: palette.accent,
                                          width: 2,
                                        ),
                                      ),
                                    ),
                                    child: Text(
                                      message.nativeText!,
                                      style: textTheme.bodySmall?.copyWith(
                                        color: palette.muted,
                                      ),
                                    ),
                                  ),
                                )
                              : const SizedBox.shrink(),
                        ),
                      if (message.audio?.isReady == true || hasNative) ...[
                        const SizedBox(height: AppSpacing.s8),
                        Align(
                          alignment: Alignment.centerRight,
                          child: Wrap(
                            spacing: AppSpacing.s6,
                            runSpacing: AppSpacing.s6,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              if (hasNative)
                                _NativeToggle(
                                  messageId: message.id,
                                  selected: showNative,
                                  onTap: onToggleNative,
                                ),
                              if (message.audio?.isReady == true)
                                AudioControl(
                                  sourceId: 'talk.msg.${message.id}',
                                  resolveUrl: () async => message.audio?.url,
                                  playTooltip: t.playReply,
                                  pauseTooltip: t.pauseReply,
                                  speedTooltip: t.speed,
                                  errorText: t.audioUnavailable,
                                  showLabel: true,
                                  playKey: Key('talk.audio.${message.id}'),
                                  speedKey: Key(
                                    'talk.audio.speed.${message.id}',
                                  ),
                                ),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
            if (isUser) ...[
              const SizedBox(width: AppSpacing.s8),
              TalkAvatar(
                key: Key('talk.avatar.${message.id}'),
                isUser: true,
                size: 32,
              ),
            ],
          ],
        ),
        if (message.corrections.isNotEmpty) ...[
          const SizedBox(height: AppSpacing.s8),
          for (var index = 0; index < message.corrections.length; index++)
            Align(
              alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 300),
                child: Padding(
                  padding: EdgeInsets.only(
                    bottom: index == message.corrections.length - 1
                        ? 0
                        : AppSpacing.s6,
                  ),
                  child: _CorrectionCard(
                    messageId: message.id,
                    index: index,
                    correction: message.corrections[index],
                    onUse: () =>
                        onUseSuggestion(message.corrections[index].suggestion),
                  ),
                ),
              ),
            ),
        ],
      ],
    );
  }
}

class _TypingMessage extends StatelessWidget {
  const _TypingMessage({required this.typingLabel});

  final String typingLabel;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const TalkAvatar(
          key: Key('talk.typing.avatar'),
          isUser: false,
          size: 32,
        ),
        const SizedBox(width: AppSpacing.s8),
        Container(
          key: const Key('talk.typing'),
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.s16,
            vertical: AppSpacing.s14,
          ),
          decoration: BoxDecoration(
            color: palette.surface,
            borderRadius: BorderRadius.circular(AppRadius.r16),
            border: Border.all(color: palette.line),
          ),
          child: Semantics(
            liveRegion: true,
            label: typingLabel,
            child: const _TypingDots(),
          ),
        ),
      ],
    );
  }
}

class _TypingDots extends StatefulWidget {
  const _TypingDots();

  @override
  State<_TypingDots> createState() => _TypingDotsState();
}

class _TypingDotsState extends State<_TypingDots>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    );
    unawaited(_controller.repeat());
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);

    return AnimatedBuilder(
      animation: _controller,
      builder: (context, child) {
        return Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (var index = 0; index < 3; index++) ...[
              if (index > 0) const SizedBox(width: AppSpacing.s4),
              _dot(palette.primary, reduceMotion ? 0.5 : _phase(index)),
            ],
          ],
        );
      },
    );
  }

  double _phase(int index) {
    final phase = (_controller.value - index * 0.18) % 1.0;
    return 0.25 + 0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * phase));
  }

  Widget _dot(Color color, double opacity) {
    return Opacity(
      opacity: opacity,
      child: Container(
        width: 6,
        height: 6,
        decoration: BoxDecoration(color: color, shape: BoxShape.circle),
      ),
    );
  }
}

class _CorrectionCard extends StatelessWidget {
  const _CorrectionCard({
    required this.messageId,
    required this.index,
    required this.correction,
    required this.onUse,
  });

  final String messageId;
  final int index;
  final MessageCorrection correction;
  final VoidCallback onUse;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final t = context.t.talk;

    return Container(
      key: Key('talk.correction.$messageId.$index'),
      padding: const EdgeInsets.all(AppSpacing.s12),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(AppRadius.r12),
        border: Border.all(color: palette.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              AppLineIcon(
                AppLineGlyph.sparkle,
                size: 16,
                color: palette.accent,
              ),
              const SizedBox(width: AppSpacing.s6),
              Text(
                t.naturalWay.toUpperCase(),
                style: AppTextStyles.eyebrow.copyWith(color: palette.muted),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.s6),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Text(
                  correction.suggestion,
                  style: textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
              const SizedBox(width: AppSpacing.s8),
              SpeechAudioButton(
                text: correction.suggestion,
                sourceId: 'talk.correction.$messageId.$index',
                playTooltip: t.playNaturalWay,
                pauseTooltip: t.pauseReply,
                speedTooltip: t.speed,
                errorText: t.audioUnavailable,
                color: palette.primary,
              ),
            ],
          ),
          if (correction.note.trim().isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s4),
            Text(
              correction.note,
              style: textTheme.bodySmall?.copyWith(color: palette.muted),
            ),
          ],
          const SizedBox(height: AppSpacing.s4),
          Row(
            children: [
              Expanded(
                child: Text(
                  '${t.youWrote}: ${correction.original}',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: AppTextStyles.caption.copyWith(color: palette.muted),
                ),
              ),
              const SizedBox(width: AppSpacing.s8),
              TextButton(
                key: Key('talk.correction.use.$messageId.$index'),
                onPressed: onUse,
                style: TextButton.styleFrom(
                  minimumSize: const Size(0, 32),
                  padding: const EdgeInsets.symmetric(
                    horizontal: AppSpacing.s10,
                  ),
                  foregroundColor: palette.primary,
                  textStyle: AppTextStyles.caption.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                child: Text(t.useThis),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _NativeToggle extends StatelessWidget {
  const _NativeToggle({
    required this.messageId,
    required this.selected,
    required this.onTap,
  });

  final String messageId;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final t = context.t.talk;

    return Semantics(
      container: true,
      button: true,
      selected: selected,
      label: selected ? t.hideNative : t.showNative,
      onTap: onTap,
      excludeSemantics: true,
      child: Material(
        color: selected ? palette.primary : palette.surfaceMuted,
        borderRadius: BorderRadius.circular(AppRadius.pill),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          key: Key('talk.native.toggle.$messageId'),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.s10,
              vertical: AppSpacing.s6,
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                AppLineIcon(
                  AppLineGlyph.translate,
                  size: 16,
                  color: selected ? palette.onPrimary : palette.primary,
                ),
                const SizedBox(width: AppSpacing.s6),
                Text(
                  t.nativeShort,
                  style: AppTextStyles.caption.copyWith(
                    color: selected ? palette.onPrimary : palette.primary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SentenceClip {
  const _SentenceClip({required this.id, required this.text});

  final String id;
  final String text;
}
