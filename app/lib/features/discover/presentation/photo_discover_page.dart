import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme/app_colors.dart';
import '../../../app/theme/app_spacing.dart';
import '../../../core/media/photo_picker.dart';
import '../../../core/widgets/app_button.dart';
import '../../../core/widgets/app_line_icon.dart';
import '../../../i18n/strings.g.dart';
import '../data/repositories/photo_scan_repository.dart';
import '../domain/photo_scan.dart';
import '../providers/photo_scan_providers.dart';
import 'widgets/photo_overlay.dart';

class PhotoDiscoverPage extends ConsumerStatefulWidget {
  const PhotoDiscoverPage({super.key});

  @override
  ConsumerState<PhotoDiscoverPage> createState() => _PhotoDiscoverPageState();
}

class _PhotoDiscoverPageState extends ConsumerState<PhotoDiscoverPage> {
  late final PhotoScanRepository _repository;
  PhotoScan? _scanToDiscard;
  bool _added = false;

  @override
  void initState() {
    super.initState();
    _repository = ref.read(photoScanRepositoryProvider);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        ref.read(photoScanControllerProvider.notifier).reset();
      }
    });
  }

  @override
  void dispose() {
    _discardScan();
    super.dispose();
  }

  void _discardScan() {
    if (_added) {
      return;
    }
    final scan = _scanToDiscard;
    if (scan == null) {
      return;
    }
    _scanToDiscard = null;
    unawaited(_deleteScan(scan));
  }

  Future<void> _deleteScan(PhotoScan scan) async {
    try {
      await _repository.delete(scan.id);
    } catch (_) {}
  }

  Future<void> _add() async {
    final items = await ref
        .read(photoScanControllerProvider.notifier)
        .addSelected();
    if (items == null || !mounted) {
      return;
    }
    _added = true;
    Navigator.of(context).pop(items);
  }

  Future<void> _pickAnother(PhotoScanController controller) async {
    final source = await showModalBottomSheet<PhotoPickSource>(
      context: context,
      builder: (sheetContext) {
        final t = sheetContext.t.photo;
        return SafeArea(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                key: const Key('photo.sheet.camera'),
                leading: const AppLineIcon(AppLineGlyph.camera),
                title: Text(t.camera),
                onTap: () =>
                    Navigator.of(sheetContext).pop(PhotoPickSource.camera),
              ),
              ListTile(
                key: const Key('photo.sheet.gallery'),
                leading: const AppLineIcon(AppLineGlyph.image),
                title: Text(t.gallery),
                onTap: () =>
                    Navigator.of(sheetContext).pop(PhotoPickSource.gallery),
              ),
            ],
          ),
        );
      },
    );
    if (source != null) {
      await controller.pick(source);
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final state = ref.watch(photoScanControllerProvider);
    final scan = state.scan;
    if (scan != null) {
      _scanToDiscard = scan;
    }
    final t = context.t.photo;
    final controller = ref.read(photoScanControllerProvider.notifier);

    return PopScope(
      onPopInvokedWithResult: (didPop, result) {
        if (didPop) {
          _discardScan();
        }
      },
      child: Scaffold(
        backgroundColor: palette.canvas,
        appBar: AppBar(
          backgroundColor: palette.canvas,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          scrolledUnderElevation: 0,
          leading: IconButton(
            key: const Key('photo.close'),
            onPressed: () => Navigator.of(context).maybePop(),
            tooltip: MaterialLocalizations.of(context).closeButtonTooltip,
            icon: const AppLineIcon(AppLineGlyph.close),
          ),
          title: Text(t.title),
          actions: [
            if (state.photo != null)
              IconButton(
                key: const Key('photo.retake'),
                onPressed: state.isScanning || state.isAdding
                    ? null
                    : () => _pickAnother(controller),
                tooltip: t.retake,
                icon: const AppLineIcon(AppLineGlyph.image),
              ),
          ],
        ),
        body: SafeArea(
          child: state.photo == null
              ? _EmptyState(
                  isPicking: state.isPicking,
                  error: state.error,
                  onPick: controller.pick,
                )
              : _content(state, controller),
        ),
      ),
    );
  }

  Widget _content(PhotoScanState state, PhotoScanController controller) {
    final palette = context.appPalette;
    final t = context.t.photo;
    final scan = state.scan;
    final error = _errorMessage(state.error);

    return Column(
      children: [
        Expanded(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageHorizontalPadding,
              AppSpacing.s8,
              AppSpacing.pageHorizontalPadding,
              AppSpacing.s16,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                PhotoOverlay(
                  photo: state.photo!,
                  scan: scan,
                  selected: state.selected,
                  onToggle: controller.toggle,
                  isScanning: state.isScanning,
                ),
                if (scan != null && scan.hasObjects && !state.isScanning) ...[
                  const SizedBox(height: AppSpacing.s16),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          t.selectedCount.replaceFirst(
                            '{count}',
                            '${state.selected.length}',
                          ),
                          style: Theme.of(
                            context,
                          ).textTheme.bodySmall?.copyWith(color: palette.muted),
                        ),
                      ),
                      Text(
                        t.selectionLimit.replaceFirst(
                          '{count}',
                          '$maxPhotoSelection',
                        ),
                        style: Theme.of(
                          context,
                        ).textTheme.bodySmall?.copyWith(color: palette.muted),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.s12),
                  PhotoObjectChips(
                    objects: scan.objects,
                    selected: state.selected,
                    onToggle: controller.toggle,
                  ),
                ],
                if (scan != null && !scan.hasObjects && !state.isScanning) ...[
                  const SizedBox(height: AppSpacing.s16),
                  Text(
                    t.noObjects,
                    style: Theme.of(
                      context,
                    ).textTheme.bodyMedium?.copyWith(color: palette.muted),
                  ),
                ],
                if (error != null) ...[
                  const SizedBox(height: AppSpacing.s16),
                  _ErrorBanner(message: error),
                ],
              ],
            ),
          ),
        ),
        _bottomBar(state, controller),
      ],
    );
  }

  Widget _bottomBar(PhotoScanState state, PhotoScanController controller) {
    final palette = context.appPalette;
    final t = context.t.photo;
    final scan = state.scan;

    final Widget action;
    if (state.isScanning) {
      action = const AppButton(label: '', onPressed: null, isLoading: true);
    } else if (scan == null) {
      action = AppButton(label: t.retry, onPressed: controller.retry);
    } else if (!scan.hasObjects) {
      action = AppButton(label: t.retry, onPressed: controller.retry);
    } else {
      action = AppButton(
        key: const Key('photo.add'),
        label: t.addToTimeline.replaceFirst(
          '{count}',
          '${state.selected.length}',
        ),
        onPressed: state.canAdd ? _add : null,
        isLoading: state.isAdding,
      );
    }

    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageHorizontalPadding,
        AppSpacing.s12,
        AppSpacing.pageHorizontalPadding,
        AppSpacing.s16,
      ),
      decoration: BoxDecoration(
        color: palette.canvas,
        border: Border(top: BorderSide(color: palette.line)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (state.isAdding)
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.s8),
              child: Text(
                t.naming,
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(color: palette.muted),
              ),
            ),
          action,
        ],
      ),
    );
  }

  String? _errorMessage(PhotoScanError? error) {
    final t = context.t.photo;
    return switch (error) {
      PhotoScanError.permissionDenied => t.permissionDenied,
      PhotoScanError.pickerFailed => t.pickerFailed,
      PhotoScanError.scanFailed => t.scanFailed,
      PhotoScanError.addFailed => t.addFailed,
      PhotoScanError.selectionLimit => t.selectionLimit.replaceFirst(
        '{count}',
        '$maxPhotoSelection',
      ),
      null => null,
    };
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({
    required this.isPicking,
    required this.error,
    required this.onPick,
  });

  final bool isPicking;
  final PhotoScanError? error;
  final Future<void> Function(PhotoPickSource source) onPick;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final t = context.t.photo;
    final textTheme = Theme.of(context).textTheme;
    final errorMessage = switch (error) {
      PhotoScanError.permissionDenied => t.permissionDenied,
      PhotoScanError.pickerFailed => t.pickerFailed,
      PhotoScanError.scanFailed => t.scanFailed,
      PhotoScanError.addFailed => t.addFailed,
      PhotoScanError.selectionLimit => t.selectionLimit.replaceFirst(
        '{count}',
        '$maxPhotoSelection',
      ),
      null => null,
    };

    return Padding(
      padding: const EdgeInsets.all(AppSpacing.pageHorizontalPadding),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 96,
            height: 96,
            decoration: BoxDecoration(
              color: palette.surface,
              borderRadius: BorderRadius.circular(AppRadius.r24),
              border: Border.all(color: palette.line),
            ),
            child: Center(
              child: AppLineIcon(
                AppLineGlyph.camera,
                size: 40,
                color: palette.primary,
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.s20),
          Text(
            t.emptyTitle,
            textAlign: TextAlign.center,
            style: textTheme.titleMedium,
          ),
          const SizedBox(height: AppSpacing.s8),
          Text(
            t.emptyBody,
            textAlign: TextAlign.center,
            style: textTheme.bodyMedium?.copyWith(color: palette.muted),
          ),
          const SizedBox(height: AppSpacing.s24),
          AppButton(
            key: const Key('photo.camera'),
            label: t.camera,
            onPressed: isPicking ? null : () => onPick(PhotoPickSource.camera),
            isLoading: isPicking,
            icon: const AppLineIcon(AppLineGlyph.camera, size: 18),
          ),
          const SizedBox(height: AppSpacing.s12),
          AppButton(
            key: const Key('photo.gallery'),
            label: t.gallery,
            onPressed: isPicking ? null : () => onPick(PhotoPickSource.gallery),
            variant: AppButtonVariant.secondary,
            icon: const AppLineIcon(AppLineGlyph.image, size: 18),
          ),
          if (errorMessage != null) ...[
            const SizedBox(height: AppSpacing.s20),
            _ErrorBanner(message: errorMessage),
          ],
        ],
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    return Container(
      padding: const EdgeInsets.all(AppSpacing.s12),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(AppRadius.r12),
        border: Border.all(color: palette.line),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          AppLineIcon(AppLineGlyph.error, size: 18, color: palette.error),
          const SizedBox(width: AppSpacing.s8),
          Expanded(
            child: Text(
              message,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: palette.error),
            ),
          ),
        ],
      ),
    );
  }
}
