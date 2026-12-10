import 'package:flutter/material.dart';
import '/auth/firebase_auth/auth_util.dart';
import '/backend/backend.dart';
import '/flutter_flow/flutter_flow_theme.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/components/home_nav_bar_widget.dart';
import '/v1/pages/childern/childen_edit_pop_up_c/childen_edit_pop_up_c_widget.dart';

class ChildSummaryWidget extends StatefulWidget {
  const ChildSummaryWidget({
    super.key,
    required this.childRef,
  });

  final DocumentReference childRef;

  static String routeName = 'childSummary';
  static String routePath = '/childSummary';

  @override
  State<ChildSummaryWidget> createState() => _ChildSummaryWidgetState();
}

class _ChildSummaryWidgetState extends State<ChildSummaryWidget> {
  final scaffoldKey = GlobalKey<ScaffoldState>();

  @override
  Widget build(BuildContext context) {
    final theme = FlutterFlowTheme.of(context);

    return StreamBuilder<ChildernRecord>(
      stream: ChildernRecord.getDocument(widget.childRef),
      builder: (context, childSnapshot) {
        if (!childSnapshot.hasData) {
          return Scaffold(
            backgroundColor: const Color(0xFFEDFFFD),
            body: Center(
              child: CircularProgressIndicator(color: theme.primary),
            ),
          );
        }

        final child = childSnapshot.data!;
        final age = _calculateAge(child.birthDay);

        return GestureDetector(
          onTap: () => FocusScope.of(context).unfocus(),
          child: Scaffold(
            key: scaffoldKey,
            backgroundColor: const Color(0xFFEDFFFD),
            body: SafeArea(
              child: Stack(
                children: [
                  SingleChildScrollView(
                    padding: const EdgeInsets.only(bottom: 100),
                    child: Column(
                      children: [
                        // Header with child info
                        _buildHeader(context, theme, child, age),

                        const SizedBox(height: 16),

                        // REMOVED: Today's Learning Task, Active Learning Paths,
                        // and learning-only Quick Stats (feature removed 2026-12 per Haley)

                        // Upcoming Events
                        _buildUpcomingEvents(context, theme, child),
                      ],
                    ),
                  ),

                  // Bottom navbar
                  const Align(
                    alignment: Alignment.bottomCenter,
                    child: HomeNavBarWidget(currentPage: HomeNavPage.home),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  String _calculateAge(DateTime? birthDate) {
    if (birthDate == null) return '';
    final now = DateTime.now();
    final years = now.year - birthDate.year;
    final months = now.month - birthDate.month;
    final adjustedMonths = months < 0 ? months + 12 : months;
    final adjustedYears = months < 0 ? years - 1 : years;

    if (adjustedYears == 0) {
      return '$adjustedMonths mo';
    } else if (adjustedMonths == 0) {
      return '$adjustedYears yr';
    } else {
      return '$adjustedYears yr $adjustedMonths mo';
    }
  }

  Widget _buildHeader(
      BuildContext context, FlutterFlowTheme theme, ChildernRecord child, String age) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: theme.secondaryBackground,
        borderRadius: const BorderRadius.vertical(bottom: Radius.circular(24)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        children: [
          // Back button and title row
          Row(
            children: [
              IconButton(
                onPressed: () => Navigator.of(context).pop(),
                icon: Icon(Icons.arrow_back_ios, color: theme.primaryText),
              ),
              Expanded(
                child: Text(
                  "${child.name}'s Summary",
                  style: theme.titleLarge.override(
                    fontFamily: FFAppState().currentFontFamily,
                    fontWeight: FontWeight.bold,
                  ),
                  textAlign: TextAlign.center,
                ),
              ),
              // Edit button
              IconButton(
                onPressed: () {
                  showDialog(
                    context: context,
                    builder: (dialogContext) {
                      return Dialog(
                        elevation: 0,
                        insetPadding: EdgeInsets.zero,
                        backgroundColor: Colors.transparent,
                        alignment: Alignment.center,
                        child: GestureDetector(
                          onTap: () {
                            FocusScope.of(dialogContext).unfocus();
                          },
                          child: ChildenEditPopUpCWidget(
                            childRow: child,
                          ),
                        ),
                      );
                    },
                  );
                },
                icon: Icon(Icons.edit_outlined, color: theme.primary),
              ),
            ],
          ),

          const SizedBox(height: 16),

          // Child avatar and info
          Row(
            children: [
              // Avatar
              Container(
                width: 80,
                height: 80,
                decoration: BoxDecoration(
                  color: child.selectedColor ?? theme.primary,
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color: (child.selectedColor ?? theme.primary).withOpacity(0.3),
                      blurRadius: 8,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: child.avatar.isNotEmpty
                    ? ClipOval(
                        child: Image.network(child.avatar, fit: BoxFit.cover),
                      )
                    : Center(
                        child: Text(
                          child.name.isNotEmpty ? child.name[0].toLowerCase() : 'c',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 32,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
              ),

              const SizedBox(width: 16),

              // Child details
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      child.name,
                      style: theme.headlineSmall.override(
                        fontFamily: FFAppState().currentFontFamily,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        Icon(Icons.cake_outlined, size: 16, color: theme.secondaryText),
                        const SizedBox(width: 4),
                        Text(
                          age,
                          style: theme.bodyMedium.override(
                            fontFamily: FFAppState().currentFontFamily,
                            color: theme.secondaryText,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // REMOVED: _buildTodaysTask (Learning Path feature removed 2026-12 per Haley)
  // REMOVED: _buildLearningPaths (Learning Path feature removed 2026-12 per Haley)
  // REMOVED: _buildLearningPathCard (Learning Path feature removed 2026-12 per Haley)
  Widget _buildUpcomingEvents(
      BuildContext context, FlutterFlowTheme theme, ChildernRecord child) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Upcoming Events',
            style: theme.titleMedium.override(
              fontFamily: FFAppState().currentFontFamily,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          StreamBuilder<List<EventAndTaskRecord>>(
            stream: queryEventAndTaskRecord(
              queryBuilder: (q) => q
                  .where('user_ref', isEqualTo: currentUserReference)
                  .where('date', isGreaterThanOrEqualTo: DateTime.now())
                  .orderBy('date'),
            ),
            builder: (context, eventSnapshot) {
              // Filter client-side for events assigned to this child
              // (supports both old selected_child and new selected_children fields)
              final filteredEvents = (eventSnapshot.data ?? []).where((event) {
                return event.selectedChild == widget.childRef ||
                    event.selectedChildren.contains(widget.childRef);
              }).take(3).toList();

              if (!eventSnapshot.hasData || filteredEvents.isEmpty) {
                return Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: theme.secondaryBackground,
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Center(
                    child: Text(
                      'No upcoming events',
                      style: theme.bodyMedium.override(
                        fontFamily: FFAppState().currentFontFamily,
                        color: theme.secondaryText,
                      ),
                    ),
                  ),
                );
              }

              return Column(
                children: filteredEvents.map((event) {
                  return Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: theme.secondaryBackground,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 40,
                          height: 40,
                          decoration: BoxDecoration(
                            color: theme.primary.withOpacity(0.1),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Center(
                            child: Text(
                              event.date != null
                                  ? '${event.date!.day}'
                                  : '-',
                              style: theme.bodyLarge.override(
                                fontFamily: FFAppState().currentFontFamily,
                                color: theme.primary,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                event.name,
                                style: theme.bodyMedium.override(
                                  fontFamily: FFAppState().currentFontFamily,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              if (event.date != null)
                                Text(
                                  DateFormat('EEEE, MMM d').format(event.date!),
                                  style: theme.bodySmall.override(
                                    fontFamily: FFAppState().currentFontFamily,
                                    color: theme.secondaryText,
                                  ),
                                ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  );
                }).toList(),
              );
            },
          ),
        ],
      ),
    );
  }

  // REMOVED: _buildQuickStats (Learning Path feature removed 2026-12 per Haley)
  // REMOVED: _buildStatItem (Learning Path feature removed 2026-12 per Haley)
}
