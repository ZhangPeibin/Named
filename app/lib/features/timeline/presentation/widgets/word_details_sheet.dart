import 'dart:async';

import 'package:flutter/material.dart';

import '../../../../app/theme/app_colors.dart';
import '../../../../app/theme/app_spacing.dart';
import '../../../../app/theme/app_text_styles.dart';
import '../../../../core/images/remote_image.dart';
import '../../../../core/widgets/app_button.dart';
import '../../../../core/widgets/app_line_icon.dart';
import '../../../../core/widgets/app_tag.dart';
import '../../../../i18n/strings.g.dart';
import '../../../discover/domain/discover.dart';
import '../../../question/presentation/ask_launcher.dart';
import '../../domain/timeline_item.dart';
import 'word_audio_button.dart';

class WordDetailsSheet extends StatefulWidget {
  const WordDetailsSheet({
    super.key,
    required this.item,
    this.known,
    this.onToggleKnown,
    this.saved,
    this.onAddToWords,
    this.detailsLoading = false,
    this.detailsError,
    this.onRetryDetails,
  });

  final TimelineWordItem item;
  final bool? known;
  final VoidCallback? onToggleKnown;
  final bool? saved;
  final Future<void> Function()? onAddToWords;
  final bool detailsLoading;
  final String? detailsError;
  final VoidCallback? onRetryDetails;

  @override
  State<WordDetailsSheet> createState() => _WordDetailsSheetState();
}

class _WordDetailsSheetState extends State<WordDetailsSheet> {
  var _accent = defaultWordAudioAccent;
  var _saving = false;
  var _saved = false;

  bool get _isSaved => _saved || widget.saved == true;

  Future<void> _addToWords() async {
    final onAddToWords = widget.onAddToWords;
    if (onAddToWords == null || _saving) {
      return;
    }
    setState(() => _saving = true);
    try {
      await onAddToWords();
      if (!mounted) {
        return;
      }
      setState(() => _saved = true);
    } catch (_) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(context.t.words.addFailed)));
    } finally {
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final word = item.word;
    if (word == null) {
      return const SizedBox.shrink();
    }

    final t = context.t.timeline;
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final ipa = word.ipa.values
        .where((value) => value.isNotEmpty)
        .toSet()
        .join(' · ');
    final sense = word.primarySense;

    return ConstrainedBox(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.sizeOf(context).height * 0.82,
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(t.wordDetails, style: textTheme.headlineMedium),
                ),
                IconButton(
                  key: const Key('wordDetails.close'),
                  onPressed: () => Navigator.of(context).pop(),
                  tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
                  icon: const AppLineIcon(AppLineGlyph.close),
                ),
              ],
            ),
            const SizedBox(height: AppSpacing.s16),
            if (item.imageUrl != null) ...[
              SizedBox(
                width: double.infinity,
                height: 180,
                child: RemoteImage(url: item.imageUrl!, fit: BoxFit.cover),
              ),
              const SizedBox(height: AppSpacing.s16),
            ],
            if (item.inputText != null && item.inputText!.trim().isNotEmpty)
              Row(
                children: [
                  Text(
                    item.inputText!,
                    style: textTheme.bodySmall?.copyWith(color: palette.muted),
                  ),
                  const SizedBox(width: AppSpacing.s8),
                  Text(
                    '→',
                    style: textTheme.bodySmall?.copyWith(color: palette.accent),
                  ),
                ],
              ),
            Text(word.spelling, style: textTheme.displayMedium),
            if (ipa.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s4),
              Text(
                ipa,
                style: textTheme.bodySmall?.copyWith(color: palette.muted),
              ),
            ],
            if ((item.word?.spelling ?? '').trim().isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s8),
              Row(
                children: [
                  _AccentToggle(
                    accent: _accent,
                    onChanged: (accent) => setState(() => _accent = accent),
                  ),
                  const SizedBox(width: AppSpacing.s8),
                  WordAudioButton(
                    audio: item.audio,
                    text: item.word?.spelling,
                    accent: _accent,
                  ),
                ],
              ),
            ],
            const SizedBox(height: AppSpacing.s8),
            TextButton.icon(
              key: const Key('wordDetails.ask'),
              onPressed: () {
                final navigator = Navigator.of(context);
                navigator.pop();
                unawaited(
                  openAsk(
                    navigator.context,
                    type: 'word',
                    ref: item.wordId,
                    quote: word.spelling,
                    suggestedQuestion:
                        'What does "${word.spelling}" mean here?',
                  ),
                );
              },
              icon: const AppLineIcon(AppLineGlyph.chat, size: 18),
              label: Text(context.t.ask.title),
            ),
            if (widget.onAddToWords != null) ...[
              const SizedBox(height: AppSpacing.s12),
              if (_isSaved)
                Row(
                  children: [
                    AppLineIcon(
                      AppLineGlyph.checkCircle,
                      size: 18,
                      color: palette.primary,
                    ),
                    const SizedBox(width: AppSpacing.s8),
                    Text(
                      context.t.words.addedToWords,
                      style: textTheme.bodyMedium?.copyWith(
                        color: palette.muted,
                      ),
                    ),
                  ],
                )
              else
                AppButton(
                  key: const Key('wordDetails.add'),
                  label: context.t.words.addToWords,
                  icon: const AppLineIcon(AppLineGlyph.bookmark, size: 18),
                  isLoading: _saving,
                  onPressed: _addToWords,
                ),
            ],
            if (widget.onToggleKnown != null) ...[
              const SizedBox(height: AppSpacing.s4),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  key: const Key('wordDetails.known'),
                  onPressed: widget.onToggleKnown,
                  icon: AppLineIcon(
                    widget.known == true
                        ? AppLineGlyph.refresh
                        : AppLineGlyph.check,
                    size: 18,
                  ),
                  label: Text(
                    widget.known == true
                        ? context.t.words.stillLearning
                        : context.t.words.knowThis,
                  ),
                ),
              ),
            ],
            if (word.pos.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s12),
              Wrap(
                spacing: AppSpacing.s6,
                runSpacing: AppSpacing.s6,
                children: [for (final pos in word.pos) AppTag(label: pos)],
              ),
            ],
            if (sense != null && sense.definitionZh.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.s12),
              Text(
                sense.definitionZh,
                style: textTheme.bodyMedium?.copyWith(color: palette.muted),
              ),
            ],
            if (word.chunks.isNotEmpty) ...[
              _SectionDivider(color: palette.line),
              _SectionLabel(label: t.chunks, color: palette.muted),
              const SizedBox(height: AppSpacing.s8),
              for (final chunk in word.chunks)
                _ChunkDetail(chunk: chunk, palette: palette),
            ],
            if (word.grammar.isNotEmpty) ...[
              _SectionDivider(color: palette.line),
              _SectionLabel(label: t.grammar, color: palette.muted),
              const SizedBox(height: AppSpacing.s6),
              Text(word.grammar, style: textTheme.bodySmall),
            ],
            if (word.varietyNotes.isNotEmpty) ...[
              _SectionDivider(color: palette.line),
              _SectionLabel(label: t.usUk, color: palette.muted),
              const SizedBox(height: AppSpacing.s8),
              for (final note in word.varietyNotes)
                _VarietyNoteDetail(note: note, palette: palette),
            ],
            if (sense != null) ...[
              _SectionDivider(color: palette.line),
              _SectionLabel(label: t.example, color: palette.muted),
              const SizedBox(height: AppSpacing.s8),
              Text(sense.exampleEn, style: textTheme.bodyMedium),
              if (sense.exampleZh.isNotEmpty) ...[
                const SizedBox(height: AppSpacing.s4),
                Text(
                  sense.exampleZh,
                  style: textTheme.bodySmall?.copyWith(color: palette.muted),
                ),
              ],
            ],
            if (word.sceneExtensions.isNotEmpty) ...[
              _SectionDivider(color: palette.line),
              _SectionLabel(label: t.sceneExtensions, color: palette.muted),
              const SizedBox(height: AppSpacing.s8),
              for (final extension in word.sceneExtensions)
                _SceneExtensionDetail(extension: extension, palette: palette),
            ],
            if (widget.detailsLoading) ...[
              _SectionDivider(color: palette.line),
              Row(
                key: const Key('wordDetails.loadingMore'),
                children: [
                  SizedBox.square(
                    dimension: 16,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: palette.primary,
                    ),
                  ),
                  const SizedBox(width: AppSpacing.s8),
                  Text(
                    context.t.words.loadingMore,
                    style: textTheme.bodySmall?.copyWith(color: palette.muted),
                  ),
                ],
              ),
              const SizedBox(height: AppSpacing.s16),
              const _DetailsSkeleton(),
            ],
            if (widget.detailsError != null) ...[
              _SectionDivider(color: palette.line),
              Text(
                widget.detailsError!,
                style: textTheme.bodySmall?.copyWith(color: palette.error),
              ),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  key: const Key('wordDetails.retryDetails'),
                  onPressed: widget.onRetryDetails,
                  child: Text(context.t.common.retry),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _DetailsSkeleton extends StatelessWidget {
  const _DetailsSkeleton();

  @override
  Widget build(BuildContext context) {
    final color = context.appPalette.surfaceMuted;
    return Column(
      key: const Key('wordDetails.skeleton'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (var section = 0; section < 3; section++) ...[
          if (section > 0) const SizedBox(height: AppSpacing.s20),
          _SkeletonBar(color: color, widthFactor: 0.28, height: 10),
          const SizedBox(height: AppSpacing.s10),
          _SkeletonBar(color: color, widthFactor: 0.92, height: 14),
          const SizedBox(height: AppSpacing.s6),
          _SkeletonBar(color: color, widthFactor: 0.72, height: 14),
        ],
      ],
    );
  }
}

class _SkeletonBar extends StatelessWidget {
  const _SkeletonBar({
    required this.color,
    required this.widthFactor,
    required this.height,
  });

  final Color color;
  final double widthFactor;
  final double height;

  @override
  Widget build(BuildContext context) {
    return FractionallySizedBox(
      alignment: Alignment.centerLeft,
      widthFactor: widthFactor,
      child: Container(
        height: height,
        decoration: BoxDecoration(
          color: color,
          borderRadius: BorderRadius.circular(AppRadius.r8),
        ),
      ),
    );
  }
}

class _AccentToggle extends StatelessWidget {
  const _AccentToggle({required this.accent, required this.onChanged});

  final WordAudioAccent accent;
  final ValueChanged<WordAudioAccent> onChanged;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;

    return Container(
      height: 34,
      padding: const EdgeInsets.all(AppSpacing.s2),
      decoration: BoxDecoration(
        color: palette.surfaceMuted,
        borderRadius: BorderRadius.circular(AppRadius.pill),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _AccentOption(
            key: const Key('wordDetails.accent.us'),
            label: 'US',
            selected: accent == WordAudioAccent.us,
            onTap: () => onChanged(WordAudioAccent.us),
          ),
          _AccentOption(
            key: const Key('wordDetails.accent.uk'),
            label: 'UK',
            selected: accent == WordAudioAccent.uk,
            onTap: () => onChanged(WordAudioAccent.uk),
          ),
        ],
      ),
    );
  }
}

class _AccentOption extends StatelessWidget {
  const _AccentOption({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;

    return Material(
      color: selected ? palette.primary : Colors.transparent,
      borderRadius: BorderRadius.circular(AppRadius.pill),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(AppRadius.pill),
        child: SizedBox(
          width: 34,
          height: 30,
          child: Center(
            child: Text(
              label,
              style: AppTextStyles.caption.copyWith(
                color: selected ? palette.onPrimary : palette.primary,
                fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _SectionDivider extends StatelessWidget {
  const _SectionDivider({required this.color});

  final Color color;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.s20),
      child: Divider(height: 1, color: color),
    );
  }
}

class _SectionLabel extends StatelessWidget {
  const _SectionLabel({required this.label, required this.color});

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.s14),
      child: Text(
        label.toUpperCase(),
        style: AppTextStyles.eyebrow.copyWith(color: color),
      ),
    );
  }
}

class _ChunkDetail extends StatelessWidget {
  const _ChunkDetail({required this.chunk, required this.palette});

  final WordChunk chunk;
  final AppPalette palette;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(chunk.phrase, style: textTheme.labelLarge),
          if (chunk.meaningZh.isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s2),
            Text(
              chunk.meaningZh,
              style: textTheme.bodySmall?.copyWith(color: palette.muted),
            ),
          ],
          if (chunk.exampleEn.isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s2),
            Text(
              chunk.exampleEn,
              style: AppTextStyles.caption.copyWith(color: palette.muted),
            ),
          ],
        ],
      ),
    );
  }
}

class _VarietyNoteDetail extends StatelessWidget {
  const _VarietyNoteDetail({required this.note, required this.palette});

  final VarietyNote note;
  final AppPalette palette;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            note.kind.toUpperCase(),
            style: AppTextStyles.caption.copyWith(color: palette.primary),
          ),
          const SizedBox(height: AppSpacing.s2),
          Text(note.descriptionZh, style: textTheme.bodySmall),
          if ((note.us ?? '').isNotEmpty || (note.uk ?? '').isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s2),
            Text(
              [
                if ((note.us ?? '').isNotEmpty) 'US: ${note.us}',
                if ((note.uk ?? '').isNotEmpty) 'UK: ${note.uk}',
              ].join(' · '),
              style: AppTextStyles.caption.copyWith(color: palette.muted),
            ),
          ],
          if ((note.exampleEn ?? '').isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s2),
            Text(
              note.exampleEn!,
              style: AppTextStyles.caption.copyWith(color: palette.muted),
            ),
          ],
        ],
      ),
    );
  }
}

class _SceneExtensionDetail extends StatelessWidget {
  const _SceneExtensionDetail({required this.extension, required this.palette});

  final SceneExtension extension;
  final AppPalette palette;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(extension.labelEn, style: textTheme.labelMedium),
          if (extension.labelZh.isNotEmpty ||
              extension.relationship.isNotEmpty) ...[
            const SizedBox(height: AppSpacing.s2),
            Text(
              [
                if (extension.labelZh.isNotEmpty) extension.labelZh,
                if (extension.relationship.isNotEmpty) extension.relationship,
              ].join(' · '),
              style: textTheme.bodySmall?.copyWith(color: palette.muted),
            ),
          ],
        ],
      ),
    );
  }
}
