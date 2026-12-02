import 'package:flutter/material.dart';

import '../../../../app/theme/app_colors.dart';
import '../../../../app/theme/app_spacing.dart';
import '../../../../app/theme/content_accent.dart';
import '../../../../core/widgets/app_line_icon.dart';
import 'spot_mark.dart';

class NamedComposer extends StatelessWidget {
  const NamedComposer({
    super.key,
    required this.controller,
    required this.hintText,
    required this.sendTooltip,
    required this.meTooltip,
    required this.askTooltip,
    required this.photoTooltip,
    required this.speakTooltip,
    required this.stopTooltip,
    required this.isSubmitting,
    required this.isRecording,
    required this.isTranscribing,
    required this.onSend,
    required this.onOpenMe,
    required this.onOpenAsk,
    required this.onOpenPhoto,
    required this.onToggleRecording,
    required this.onChanged,
  });

  final TextEditingController controller;
  final String hintText;
  final String sendTooltip;
  final String meTooltip;
  final String askTooltip;
  final String photoTooltip;
  final String speakTooltip;
  final String stopTooltip;
  final bool isSubmitting;
  final bool isRecording;
  final bool isTranscribing;
  final VoidCallback onSend;
  final VoidCallback onOpenMe;
  final VoidCallback onOpenAsk;
  final VoidCallback onOpenPhoto;
  final VoidCallback onToggleRecording;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.s16,
        AppSpacing.s8,
        AppSpacing.s16,
        AppSpacing.s12,
      ),
      decoration: BoxDecoration(color: palette.canvas),
      child: SizedBox(
        height: 52,
        child: Stack(
          children: [
            Positioned.fill(
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: AppSpacing.s6),
                decoration: BoxDecoration(
                  color: palette.surface,
                  borderRadius: BorderRadius.circular(AppRadius.r18),
                  border: Border.all(color: palette.line),
                ),
                child: Row(
                  children: [
                    const SizedBox(width: AppSpacing.s4),
                    Tooltip(
                      message: meTooltip,
                      child: InkWell(
                        key: const Key('timeline.me'),
                        onTap: onOpenMe,
                        borderRadius: BorderRadius.circular(AppRadius.pill),
                        child: const SizedBox(
                          width: 44,
                          height: 44,
                          child: Center(child: UserMark()),
                        ),
                      ),
                    ),
                    const SizedBox(width: AppSpacing.s6),
                    Expanded(
                      child: TextField(
                        key: const Key('timeline.composer'),
                        controller: controller,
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
                    SizedBox.square(
                      dimension: 36,
                      child: IconButton(
                        key: const Key('timeline.ask'),
                        onPressed: onOpenAsk,
                        tooltip: askTooltip,
                        style: IconButton.styleFrom(
                          foregroundColor: ContentAccents.ask(context),
                          minimumSize: const Size.square(36),
                          maximumSize: const Size.square(36),
                          padding: EdgeInsets.zero,
                        ),
                        icon: const AppLineIcon(AppLineGlyph.chat, size: 18),
                      ),
                    ),
                    SizedBox.square(
                      dimension: 36,
                      child: IconButton(
                        key: const Key('timeline.camera'),
                        onPressed: isSubmitting ? null : onOpenPhoto,
                        tooltip: photoTooltip,
                        style: IconButton.styleFrom(
                          foregroundColor: palette.primary,
                          minimumSize: const Size.square(36),
                          maximumSize: const Size.square(36),
                          padding: EdgeInsets.zero,
                        ),
                        icon: const AppLineIcon(AppLineGlyph.camera, size: 19),
                      ),
                    ),
                    SizedBox.square(
                      dimension: 36,
                      child: IconButton(
                        key: const Key('timeline.voice'),
                        onPressed: isSubmitting || isTranscribing
                            ? null
                            : onToggleRecording,
                        tooltip: isRecording ? stopTooltip : speakTooltip,
                        style: IconButton.styleFrom(
                          backgroundColor: isRecording
                              ? palette.accent
                              : Colors.transparent,
                          foregroundColor: isRecording
                              ? palette.onPrimary
                              : palette.primary,
                          disabledBackgroundColor: Colors.transparent,
                          disabledForegroundColor: palette.muted,
                          minimumSize: const Size.square(36),
                          maximumSize: const Size.square(36),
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
                                isRecording
                                    ? AppLineGlyph.stop
                                    : AppLineGlyph.mic,
                                size: 20,
                                color: isRecording
                                    ? palette.onPrimary
                                    : palette.primary,
                              ),
                      ),
                    ),
                    ValueListenableBuilder<TextEditingValue>(
                      valueListenable: controller,
                      builder: (context, value, child) {
                        final enabled =
                            value.text.trim().isNotEmpty && !isSubmitting;
                        return SizedBox.square(
                          dimension: 36,
                          child: IconButton(
                            key: const Key('timeline.send'),
                            onPressed: enabled ? onSend : null,
                            tooltip: sendTooltip,
                            style: IconButton.styleFrom(
                              backgroundColor: Colors.transparent,
                              foregroundColor: palette.primary,
                              disabledBackgroundColor: Colors.transparent,
                              disabledForegroundColor: palette.muted,
                              minimumSize: const Size.square(36),
                              maximumSize: const Size.square(36),
                              padding: EdgeInsets.zero,
                            ),
                            icon: isSubmitting
                                ? SizedBox.square(
                                    dimension: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: palette.primary,
                                    ),
                                  )
                                : AppLineIcon(
                                    AppLineGlyph.arrowUp,
                                    size: 18,
                                    color: enabled
                                        ? palette.primary
                                        : palette.muted,
                                  ),
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
