import 'package:flutter/material.dart';

import '../../../../app/theme/app_colors.dart';
import '../../../../app/theme/app_spacing.dart';
import '../../../../core/media/photo_picker.dart';
import '../../../../i18n/strings.g.dart';
import '../../domain/photo_scan.dart';

class PhotoOverlay extends StatelessWidget {
  const PhotoOverlay({
    super.key,
    required this.photo,
    required this.scan,
    required this.selected,
    required this.onToggle,
    this.isScanning = false,
  });

  final PickedPhoto photo;
  final PhotoScan? scan;
  final Set<String> selected;
  final ValueChanged<String> onToggle;
  final bool isScanning;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final objects = scan?.objects ?? const <PhotoObject>[];
    final width = scan?.width ?? photo.width;
    final height = scan?.height ?? photo.height;
    final aspectRatio = width > 0 && height > 0 ? width / height : 4 / 3;

    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.r18),
      child: AspectRatio(
        aspectRatio: aspectRatio,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final canvasWidth = constraints.maxWidth;
            final canvasHeight = constraints.maxHeight;
            return Stack(
              fit: StackFit.expand,
              children: [
                Image.memory(photo.bytes, fit: BoxFit.fill),
                if (isScanning)
                  ColoredBox(
                    color: palette.ink.withValues(alpha: 0.42),
                    child: Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          SizedBox.square(
                            dimension: 28,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.4,
                              color: palette.onPrimary,
                            ),
                          ),
                          const SizedBox(height: AppSpacing.s12),
                          Text(
                            context.t.photo.scanning,
                            textAlign: TextAlign.center,
                            style: Theme.of(context).textTheme.bodyMedium
                                ?.copyWith(color: palette.onPrimary),
                          ),
                        ],
                      ),
                    ),
                  )
                else
                  for (final object in objects)
                    if (object.hasBox)
                      _PhotoBox(
                        object: object,
                        canvasWidth: canvasWidth,
                        canvasHeight: canvasHeight,
                        isSelected: selected.contains(object.id),
                        onTap: () => onToggle(object.id),
                      ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _PhotoBox extends StatelessWidget {
  const _PhotoBox({
    required this.object,
    required this.canvasWidth,
    required this.canvasHeight,
    required this.isSelected,
    required this.onTap,
  });

  final PhotoObject object;
  final double canvasWidth;
  final double canvasHeight;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    final box = object.box;
    final left = (box[0].clamp(0.0, 1.0)) * canvasWidth;
    final top = (box[1].clamp(0.0, 1.0)) * canvasHeight;
    final right = (box[2].clamp(0.0, 1.0)) * canvasWidth;
    final bottom = (box[3].clamp(0.0, 1.0)) * canvasHeight;
    final width = (right - left).clamp(28.0, canvasWidth);
    final height = (bottom - top).clamp(28.0, canvasHeight);
    final safeLeft = left.clamp(0.0, canvasWidth - width);
    final safeTop = top.clamp(0.0, canvasHeight - height);

    return Positioned(
      left: safeLeft,
      top: safeTop,
      width: width,
      height: height,
      child: GestureDetector(
        key: Key('photo.box.${object.id}'),
        behavior: HitTestBehavior.opaque,
        onTap: onTap,
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            Positioned.fill(
              child: Container(
                decoration: BoxDecoration(
                  border: Border.all(
                    color: isSelected ? palette.primary : palette.onPrimary,
                    width: isSelected ? 2.6 : 1.4,
                  ),
                  borderRadius: BorderRadius.circular(AppRadius.r8),
                  color: isSelected
                      ? palette.primary.withValues(alpha: 0.12)
                      : palette.ink.withValues(alpha: 0.04),
                ),
              ),
            ),
            Positioned(
              left: 4,
              top: 4,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: AppSpacing.s8,
                  vertical: AppSpacing.s2,
                ),
                decoration: BoxDecoration(
                  color: isSelected ? palette.primary : palette.surface,
                  borderRadius: BorderRadius.circular(AppRadius.pill),
                  border: Border.all(
                    color: isSelected ? palette.primary : palette.line,
                  ),
                ),
                child: Text(
                  object.labelEn,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: textTheme.labelSmall?.copyWith(
                    color: isSelected ? palette.onPrimary : palette.ink,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class PhotoObjectChips extends StatelessWidget {
  const PhotoObjectChips({
    super.key,
    required this.objects,
    required this.selected,
    required this.onToggle,
  });

  final List<PhotoObject> objects;
  final Set<String> selected;
  final ValueChanged<String> onToggle;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final textTheme = Theme.of(context).textTheme;
    return Wrap(
      spacing: AppSpacing.s8,
      runSpacing: AppSpacing.s8,
      children: [
        for (final object in objects)
          FilterChip(
            key: Key('photo.chip.${object.id}'),
            selected: selected.contains(object.id),
            onSelected: (_) => onToggle(object.id),
            showCheckmark: false,
            backgroundColor: palette.surface,
            selectedColor: palette.primary,
            side: BorderSide(
              color: selected.contains(object.id)
                  ? palette.primary
                  : palette.line,
            ),
            label: Text(
              '${object.labelEn}  ${object.labelZh}',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: textTheme.labelMedium?.copyWith(
                color: selected.contains(object.id)
                    ? palette.onPrimary
                    : palette.ink,
              ),
            ),
          ),
      ],
    );
  }
}
