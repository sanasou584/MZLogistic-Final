import 'package:flutter/material.dart';

import '../core/api.dart';
import '../widgets/global_theme_toggle.dart';
import '../widgets/planning_google_map.dart';

const _navy = Color(0xFF1A2B4A);
const _amber = Color(0xFFF59E0B);

class ColisAffectesScreen extends StatefulWidget {
  const ColisAffectesScreen({super.key});

  @override
  State<ColisAffectesScreen> createState() => _ColisAffectesScreenState();
}

class _ColisAffectesScreenState extends State<ColisAffectesScreen> {
  bool loading = true;
  String error = '';
  List<Map<String, dynamic>> parcels = [];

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
      final data = await Api.getJson('/courier/colis-affectes');
      final raw = data['parcels'];
      final rows = raw is List
          ? raw.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
          : <Map<String, dynamic>>[];
      if (!mounted) return;
      setState(() => parcels = rows);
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

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final muted = isDark ? Colors.white70 : const Color(0xFF64748B);

    return Scaffold(
      backgroundColor: isDark ? const Color(0xFF080E1A) : const Color(0xFFF2F4F9),
      appBar: AppBar(
        backgroundColor: _navy,
        foregroundColor: Colors.white,
        title: const Text('Mes colis affectés'),
        actions: [const ThemeIconButton(), IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded))],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(18),
          children: [
            Container(
              padding: const EdgeInsets.all(17),
              decoration: BoxDecoration(color: _navy, borderRadius: BorderRadius.circular(22)),
              child: Row(
                children: [
                  const CircleAvatar(backgroundColor: _amber, child: Icon(Icons.inventory_2_rounded, color: _navy)),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Colis affectés à mes tournées', style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w900)),
                        const SizedBox(height: 4),
                        Text('${parcels.length} colis affecté${parcels.length > 1 ? 's' : ''}', style: const TextStyle(color: Colors.white70)),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            if (loading)
              const Padding(padding: EdgeInsets.all(28), child: Center(child: CircularProgressIndicator(color: _amber)))
            else if (error.isNotEmpty)
              Card(child: Padding(padding: const EdgeInsets.all(16), child: Text(error)))
            else if (parcels.isEmpty)
              const Card(child: Padding(padding: EdgeInsets.all(18), child: Text('Aucun colis affecté pour le moment.')))
            else
              ...parcels.map((parcel) => Card(
                elevation: 0,
                margin: const EdgeInsets.only(bottom: 11),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(17),
                  side: BorderSide(color: isDark ? Colors.white12 : const Color(0xFFE2E8F0)),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(15),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 38,
                            height: 38,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(color: const Color(0xFFFFF3D6), borderRadius: BorderRadius.circular(12)),
                            child: Text('${parcel['order'] ?? '-'}', style: const TextStyle(color: _amber, fontWeight: FontWeight.w900)),
                          ),
                          const SizedBox(width: 10),
                          Expanded(child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(parcel['tracking_number']?.toString() ?? 'Colis', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
                              const SizedBox(height: 2),
                              Text(parcel['tournee_name']?.toString() ?? 'Tournée', style: TextStyle(color: muted, fontSize: 12)),
                            ],
                          )),
                          _StatusBadge(value: parcel['status']?.toString() ?? 'affecte'),
                        ],
                      ),
                      const SizedBox(height: 13),
                      _Row(icon: Icons.location_on_outlined, text: parcel['address']?.toString() ?? '-'),
                      _Row(icon: Icons.person_outline_rounded, text: parcel['recipient']?.toString() ?? '-'),
                      _Row(icon: Icons.phone_outlined, text: parcel['recipient_phone']?.toString() ?? '-'),
                      const Divider(height: 22),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          _Chip(text: '${parcel['weight_kg'] ?? 0} kg'),
                          _Chip(text: parcel['priority']?.toString() ?? 'normal'),
                          _Chip(text: '${_date(parcel['execution_date'])} · ${parcel['start_hour'] ?? '-'}h'),
                          _Chip(text: parcel['vehicle_registration']?.toString() ?? '-'),
                        ],
                      ),
                      const SizedBox(height: 12),
                      SizedBox(
                        width: double.infinity,
                        child: OutlinedButton.icon(
                          onPressed: () => showDialog<void>(
                            context: context,
                            builder: (dialogContext) => Dialog(
                              insetPadding: const EdgeInsets.all(18),
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 720),
                                child: Padding(
                                  padding: const EdgeInsets.all(16),
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Row(
                                        children: [
                                          Expanded(
                                            child: Text(
                                              parcel['tracking_number']?.toString() ?? 'Colis affecté',
                                              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w900),
                                            ),
                                          ),
                                          IconButton(
                                            onPressed: () => Navigator.of(dialogContext).pop(),
                                            icon: const Icon(Icons.close_rounded),
                                          ),
                                        ],
                                      ),
                                      Text(parcel['address']?.toString() ?? '-', style: TextStyle(color: muted)),
                                      const SizedBox(height: 12),
                                      ParcelGoogleMap(parcel: parcel),
                                      const SizedBox(height: 8),
                                      const Text(
                                        'Carte de planification uniquement — aucune position temps réel du livreur.',
                                        style: TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            ),
                          ),
                          icon: const Icon(Icons.map_outlined),
                          label: const Text('Voir le colis sur Google Maps'),
                        ),
                      ),
                    ],
                  ),
                ),
              )),
          ],
        ),
      ),
    );
  }
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.value});
  final String value;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
    decoration: BoxDecoration(color: const Color(0xFFEAF7EF), borderRadius: BorderRadius.circular(999)),
    child: Text(value, style: const TextStyle(color: Color(0xFF168447), fontWeight: FontWeight.w800, fontSize: 11)),
  );
}

class _Row extends StatelessWidget {
  const _Row({required this.icon, required this.text});
  final IconData icon;
  final String text;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 7),
    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [Icon(icon, size: 17, color: const Color(0xFF64748B)), const SizedBox(width: 8), Expanded(child: Text(text))]),
  );
}

class _Chip extends StatelessWidget {
  const _Chip({required this.text});
  final String text;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
    decoration: BoxDecoration(
      color: Theme.of(context).brightness == Brightness.dark ? Colors.white.withOpacity(0.06) : const Color(0xFFF1F5F9),
      borderRadius: BorderRadius.circular(999),
    ),
    child: Text(text, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
  );
}
