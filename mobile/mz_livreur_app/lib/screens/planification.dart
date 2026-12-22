import 'package:flutter/material.dart';

import '../core/api.dart';
import '../widgets/global_theme_toggle.dart';
import '../widgets/planning_google_map.dart';

const _navy = Color(0xFF1A2B4A);
const _amber = Color(0xFFF59E0B);

class PlanificationScreen extends StatefulWidget {
  const PlanificationScreen({super.key});

  @override
  State<PlanificationScreen> createState() => _PlanificationScreenState();
}

class _PlanificationScreenState extends State<PlanificationScreen> {
  bool loading = true;
  String error = '';
  List<Map<String, dynamic>> routes = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = '';
    });
    try {
      final data = await Api.getJson('/courier/planification');
      final raw = data['routes'];
      final parsed = raw is List
          ? raw.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
          : <Map<String, dynamic>>[];
      if (!mounted) return;
      setState(() => routes = parsed);
    } on ApiException catch (exception) {
      if (mounted) setState(() => error = exception.message);
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  String _date(dynamic value) {
    final parsed = DateTime.tryParse(value?.toString() ?? '');
    if (parsed == null) return '-';
    return '${parsed.day.toString().padLeft(2, '0')}/${parsed.month.toString().padLeft(2, '0')}/${parsed.year}';
  }

  String _distance(dynamic value) {
    final parsed = num.tryParse(value?.toString() ?? '');
    return parsed == null ? '-' : '${parsed.toStringAsFixed(parsed >= 100 ? 0 : 1)} km';
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final cardColor = isDark ? const Color(0xFF101A2C) : Colors.white;
    final muted = isDark ? Colors.white70 : const Color(0xFF64748B);

    return Scaffold(
      backgroundColor: isDark ? const Color(0xFF080E1A) : const Color(0xFFF2F4F9),
      appBar: AppBar(
        backgroundColor: _navy,
        foregroundColor: Colors.white,
        title: const Text('Ma planification'),
        actions: [
          const ThemeIconButton(),
          IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(18),
          children: [
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: _navy,
                borderRadius: BorderRadius.circular(22),
              ),
              child: const Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CircleAvatar(
                    backgroundColor: _amber,
                    child: Icon(Icons.route_rounded, color: _navy),
                  ),
                  SizedBox(width: 13),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Tournées qui me sont affectées',
                          style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w900),
                        ),
                        SizedBox(height: 5),
                        Text(
                          'Ordre des arrêts calculé lors de la planification. Aucun suivi GPS en temps réel.',
                          style: TextStyle(color: Colors.white70, height: 1.35),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            if (loading)
              const Padding(
                padding: EdgeInsets.all(28),
                child: Center(child: CircularProgressIndicator(color: _amber)),
              )
            else if (error.isNotEmpty)
              _MessageCard(message: error, color: Colors.red.shade700)
            else if (routes.isEmpty)
              const _MessageCard(message: 'Aucune tournée acceptée ne vous est affectée.', color: _navy)
            else
              ...routes.map((route) {
                final stops = route['stops'] is List ? route['stops'] as List : const [];
                return Card(
                  color: cardColor,
                  elevation: 0,
                  margin: const EdgeInsets.only(bottom: 14),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(18),
                    side: BorderSide(color: isDark ? Colors.white12 : const Color(0xFFE2E8F0)),
                  ),
                  child: Theme(
                    data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                    child: ExpansionTile(
                      tilePadding: const EdgeInsets.fromLTRB(16, 10, 12, 10),
                      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                      leading: const CircleAvatar(
                        backgroundColor: Color(0xFFFFF3D6),
                        child: Icon(Icons.alt_route_rounded, color: _amber),
                      ),
                      title: Text(
                        route['name']?.toString() ?? 'Tournée',
                        style: const TextStyle(fontWeight: FontWeight.w900),
                      ),
                      subtitle: Padding(
                        padding: const EdgeInsets.only(top: 5),
                        child: Text(
                          '${_date(route['execution_date'])} · ${route['start_hour'] ?? '-'}h · ${route['region'] ?? '-'}',
                          style: TextStyle(color: muted),
                        ),
                      ),
                      children: [
                        _InfoGrid(route: route, distance: _distance),
                        const SizedBox(height: 14),
                        PlanningGoogleMap(route: route),
                        const SizedBox(height: 14),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: Text(
                            'Ordre des arrêts (${stops.length})',
                            style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15),
                          ),
                        ),
                        const SizedBox(height: 8),
                        ...stops.map((rawStop) {
                          final stop = rawStop is Map ? Map<String, dynamic>.from(rawStop) : <String, dynamic>{};
                          return _StopTile(stop: stop, muted: muted);
                        }),
                      ],
                    ),
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }
}

class _InfoGrid extends StatelessWidget {
  const _InfoGrid({required this.route, required this.distance});

  final Map<String, dynamic> route;
  final String Function(dynamic) distance;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: Theme.of(context).brightness == Brightness.dark ? Colors.white.withOpacity(0.04) : const Color(0xFFF8FAFC),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Wrap(
        spacing: 16,
        runSpacing: 12,
        children: [
          _Info(label: 'Dépôt', value: route['depot_label']?.toString() ?? route['depot_depart']?.toString() ?? '-'),
          _Info(label: 'Véhicule', value: route['vehicle_registration']?.toString() ?? '-'),
          _Info(label: 'Colis', value: '${route['parcel_count'] ?? 0}'),
          _Info(label: 'Distance', value: distance(route['distance_km'])),
          _Info(label: 'Poids total', value: '${route['total_weight_kg'] ?? 0} kg'),
        ],
      ),
    );
  }
}

class _Info extends StatelessWidget {
  const _Info({required this.label, required this.value});
  final String label;
  final String value;
  @override
  Widget build(BuildContext context) => SizedBox(
    width: 135,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 11, color: Color(0xFF94A3B8), fontWeight: FontWeight.w800)),
        const SizedBox(height: 2),
        Text(value, style: const TextStyle(fontWeight: FontWeight.w800)),
      ],
    ),
  );
}

class _StopTile extends StatelessWidget {
  const _StopTile({required this.stop, required this.muted});
  final Map<String, dynamic> stop;
  final Color muted;

  @override
  Widget build(BuildContext context) {
    final order = stop['order'] ?? '-';
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 32,
            height: 32,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: _navy, borderRadius: BorderRadius.circular(10)),
            child: Text('$order', style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900)),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Container(
              padding: const EdgeInsets.all(11),
              decoration: BoxDecoration(
                border: Border.all(color: Theme.of(context).brightness == Brightness.dark ? Colors.white12 : const Color(0xFFE2E8F0)),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(stop['tracking_number']?.toString() ?? 'Colis', style: const TextStyle(fontWeight: FontWeight.w900)),
                  const SizedBox(height: 3),
                  Text(stop['address']?.toString() ?? '-', style: TextStyle(color: muted)),
                  const SizedBox(height: 4),
                  Text('${stop['recipient'] ?? '-'} · ${stop['weight_kg'] ?? 0} kg', style: TextStyle(color: muted, fontSize: 12)),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({required this.message, required this.color});
  final String message;
  final Color color;
  @override
  Widget build(BuildContext context) => Card(
    elevation: 0,
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Row(children: [Icon(Icons.info_outline_rounded, color: color), const SizedBox(width: 10), Expanded(child: Text(message))]),
    ),
  );
}
