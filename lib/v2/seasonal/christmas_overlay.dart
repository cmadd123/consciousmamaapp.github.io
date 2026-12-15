import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Purely-cosmetic Christmas treatment: a whisper of evergreen at the top and
/// warm red at the bottom, plus soft snowflakes drifting down over the whole
/// app. Same pattern as [IndependenceDayOverlay]: wired once in main.dart via
/// `MaterialApp.router(builder: ...)`, so it rides on top of every screen with
/// no per-screen changes.
///
/// No start gate — it shows as soon as it ships — and it auto-retires after
/// the end of January 1, 2027, after which it's a complete no-op (returns the
/// child untouched), so nothing needs to be removed. Set [debugForceOn] = true
/// to preview it again after it has retired.
class ChristmasOverlay extends StatefulWidget {
  final Widget child;
  const ChristmasOverlay({super.key, required this.child});

  /// Manual override to preview the theme after it auto-retires. Normally false.
  static const bool debugForceOn = false;

  /// Active from whenever it ships through the end of January 1, 2027.
  static bool isActive([DateTime? now]) {
    if (debugForceOn) return true;
    final today = now ?? DateTime.now();
    return today.isBefore(DateTime(2027, 1, 2)); // midnight after Jan 1
  }

  @override
  State<ChristmasOverlay> createState() => _ChristmasOverlayState();
}

class _ChristmasOverlayState extends State<ChristmasOverlay>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final List<_Flake> _flakes;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 14),
    )..repeat();

    // Fixed seed → stable flake layout across rebuilds (no flicker/jump).
    final rnd = math.Random(1225);
    _flakes = List.generate(22, (i) {
      return _Flake(
        x: rnd.nextDouble(),
        baseY: rnd.nextDouble(),
        size: 2.5 + rnd.nextDouble() * 4.5,
        speed: 0.5 + rnd.nextDouble() * 0.8,
        sway: 0.006 + rnd.nextDouble() * 0.014,
        phase: rnd.nextDouble(),
      );
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!ChristmasOverlay.isActive()) return widget.child;

    return Stack(
      children: [
        widget.child,
        // 1) Soft festive wash — evergreen at top, warm red at bottom.
        Positioned.fill(
          child: IgnorePointer(
            child: DecoratedBox(
              decoration: const BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    Color(0x142E6B3F), // ~8% evergreen
                    Color(0x00000000), // transparent middle
                    Color(0x12B8323A), // ~7% warm red
                  ],
                  stops: [0.0, 0.5, 1.0],
                ),
              ),
            ),
          ),
        ),
        // 2) Falling snow (isolated repaint for performance).
        Positioned.fill(
          child: IgnorePointer(
            child: RepaintBoundary(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (context, _) => CustomPaint(
                  painter: _SnowPainter(_flakes, _controller.value),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _Flake {
  final double x; // 0..1 horizontal
  final double baseY; // 0..1 starting vertical
  final double size; // px radius
  final double speed; // vertical fall per loop
  final double sway; // horizontal wobble amplitude (fraction of width)
  final double phase; // wobble/fade offset
  const _Flake({
    required this.x,
    required this.baseY,
    required this.size,
    required this.speed,
    required this.sway,
    required this.phase,
  });
}

class _SnowPainter extends CustomPainter {
  final List<_Flake> flakes;
  final double t; // 0..1 animation value
  _SnowPainter(this.flakes, this.t);

  @override
  void paint(Canvas canvas, Size size) {
    for (final f in flakes) {
      // Fall gently downward, wrapping around the bottom.
      final y = (((f.baseY + t * f.speed) % 1.0) + 1.0) % 1.0;
      // Side-to-side drift so the flakes don't fall in straight lines.
      final x = f.x + f.sway * math.sin((t * 2 + f.phase) * 2 * math.pi);
      // Kept faint so content stays readable; larger flakes a touch brighter.
      final alpha = 0.22 + 0.18 * (0.5 + 0.5 * math.sin((t + f.phase) * 2 * math.pi));
      final paint = Paint()..color = Colors.white.withValues(alpha: alpha);
      canvas.drawCircle(Offset(x * size.width, y * size.height), f.size, paint);
    }
  }

  @override
  bool shouldRepaint(_SnowPainter old) => old.t != t;
}
