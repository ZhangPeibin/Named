import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/theme/app_colors.dart';
import '../../app/theme/app_spacing.dart';
import '../../i18n/strings.g.dart';
import 'image_providers.dart';

class RemoteImage extends ConsumerStatefulWidget {
  const RemoteImage({
    super.key,
    required this.url,
    this.width,
    this.height,
    this.fit = BoxFit.cover,
    this.borderRadius,
  });

  final String url;
  final double? width;
  final double? height;
  final BoxFit fit;
  final BorderRadius? borderRadius;

  @override
  ConsumerState<RemoteImage> createState() => _RemoteImageState();
}

class _RemoteImageState extends ConsumerState<RemoteImage> {
  late Future<Uint8List> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  @override
  void didUpdateWidget(covariant RemoteImage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.url != widget.url) {
      _future = _load();
    }
  }

  Future<Uint8List> _load() {
    return ref.read(imageBytesRepositoryProvider).fetch(widget.url);
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.appPalette;
    final radius = widget.borderRadius ?? BorderRadius.circular(AppRadius.r12);
    return ClipRRect(
      borderRadius: radius,
      child: SizedBox(
        width: widget.width,
        height: widget.height,
        child: FutureBuilder<Uint8List>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return ColoredBox(
                color: palette.surfaceMuted,
                child: Center(
                  child: Icon(
                    Icons.broken_image_outlined,
                    size: 20,
                    color: palette.muted,
                    semanticLabel: context.t.photo.imageUnavailable,
                  ),
                ),
              );
            }
            final bytes = snapshot.data;
            if (bytes == null) {
              return ColoredBox(color: palette.surfaceMuted);
            }
            return Image.memory(bytes, fit: widget.fit);
          },
        ),
      ),
    );
  }
}
