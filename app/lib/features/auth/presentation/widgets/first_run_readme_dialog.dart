import 'package:flutter/material.dart';

import '../../../../app/theme/app_colors.dart';
import '../../../../app/theme/app_spacing.dart';
import '../../../../app/theme/app_text_styles.dart';
import '../../../../i18n/strings_zh.g.dart';

class FirstRunReadmeDialog extends StatelessWidget {
  const FirstRunReadmeDialog({super.key});

  @override
  Widget build(BuildContext context) {
    final t = TranslationsZh().readme;
    final palette = context.appPalette;

    return PopScope(
      canPop: false,
      child: Dialog(
        key: const Key('readme.dialog'),
        backgroundColor: palette.surface,
        insetPadding: const EdgeInsets.symmetric(horizontal: AppSpacing.s24),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.r24),
        ),
        child: ConstrainedBox(
          constraints: BoxConstraints(
            maxWidth: 360,
            maxHeight: MediaQuery.sizeOf(context).height * 0.82,
          ),
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.s24,
              AppSpacing.s24,
              AppSpacing.s24,
              AppSpacing.s20,
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  t.title,
                  style: AppTextStyles.sectionTitle.copyWith(
                    color: palette.ink,
                  ),
                ),
                const SizedBox(height: AppSpacing.s8),
                Text(
                  t.intro,
                  style: AppTextStyles.body.copyWith(color: palette.muted),
                ),
                const SizedBox(height: AppSpacing.s20),
                _ReadmeBullet(text: t.photo),
                _ReadmeBullet(text: t.talk),
                _ReadmeBullet(text: t.timeline),
                _ReadmeBullet(text: t.companion),
                const SizedBox(height: AppSpacing.s4),
                Text(
                  t.photoNote,
                  style: AppTextStyles.bodySmall.copyWith(color: palette.muted),
                ),
                const SizedBox(height: AppSpacing.s24),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    key: const Key('readme.start'),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(AppSize.buttonHeight),
                      textStyle: AppTextStyles.button,
                    ),
                    onPressed: () => Navigator.of(context).pop(),
                    child: Text(t.start),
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

class _ReadmeBullet extends StatelessWidget {
  const _ReadmeBullet({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 7),
            child: Container(
              width: 5,
              height: 5,
              decoration: BoxDecoration(
                color: palette.accent,
                shape: BoxShape.circle,
              ),
            ),
          ),
          const SizedBox(width: AppSpacing.s12),
          Expanded(
            child: Text(
              text,
              style: AppTextStyles.body.copyWith(color: palette.ink),
            ),
          ),
        ],
      ),
    );
  }
}
