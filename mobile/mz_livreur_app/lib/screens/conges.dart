import 'package:flutter/material.dart';

import '../core/api.dart';
import '../core/storage.dart';
import '../widgets/global_theme_toggle.dart';

const _navy = Color(0xFF1A2B4A);
const _amber = Color(0xFFF59E0B);
const _danger = Color(0xFFEF4444);
const _success = Color(0xFF16A34A);

class CongesScreen extends StatefulWidget {
  const CongesScreen({super.key});

  @override
  State<CongesScreen> createState() => _CongesScreenState();
}

class _CongesScreenState extends State<CongesScreen> {
  final TextEditingController _descriptionController = TextEditingController();

  DateTime? _startDate;
  DateTime? _endDate;
  List<Map<String, dynamic>> _requests = <Map<String, dynamic>>[];
  bool _loading = true;
  bool _saving = false;
  String _error = '';
  String _successMessage = '';

  @override
  void initState() {
    super.initState();
    _loadRequests();
  }

  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }

  String _dateKey(DateTime value) {
    final year = value.year.toString().padLeft(4, '0');
    final month = value.month.toString().padLeft(2, '0');
    final day = value.day.toString().padLeft(2, '0');
    return '$year-$month-$day';
  }

  String _formatDate(dynamic raw) {
    final value = raw?.toString().trim() ?? '';
    if (value.isEmpty) return '-';
    final parsed = DateTime.tryParse(value);
    if (parsed == null) return value;
    return '${parsed.day.toString().padLeft(2, '0')}/'
        '${parsed.month.toString().padLeft(2, '0')}/'
        '${parsed.year}';
  }

  Future<void> _handleAuthenticationError(ApiException exception) async {
    if (exception.statusCode != 401 && exception.statusCode != 403) return;
    await Storage.clearToken();
    if (!mounted) return;
    Navigator.pushNamedAndRemoveUntil(
      context,
      '/login',
      (_) => false,
      arguments: exception.message,
    );
  }

  Future<void> _loadRequests() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = '';
      });
    }

    try {
      final response = await Api.getJson('/courier/leaves');
      final rawItems = response['data'];
      final items = rawItems is List
          ? rawItems
              .whereType<Map>()
              .map((item) => Map<String, dynamic>.from(item))
              .toList()
          : <Map<String, dynamic>>[];

      if (!mounted) return;
      setState(() => _requests = items);
    } on ApiException catch (exception) {
      await _handleAuthenticationError(exception);
      if (!mounted || exception.statusCode == 401 || exception.statusCode == 403) {
        return;
      }
      setState(() => _error = exception.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<DateTime?> _pickDate(DateTime? initialDate) async {
    final today = DateUtils.dateOnly(DateTime.now());
    return showDatePicker(
      context: context,
      initialDate: initialDate ?? today,
      firstDate: today,
      lastDate: DateTime(today.year + 3, 12, 31),
      helpText: 'Choisir une date',
      cancelText: 'Annuler',
      confirmText: 'Valider',
    );
  }

  Future<void> _chooseStartDate() async {
    final selected = await _pickDate(_startDate);
    if (selected == null || !mounted) return;
    setState(() {
      _startDate = DateUtils.dateOnly(selected);
      if (_endDate != null && _endDate!.isBefore(_startDate!)) {
        _endDate = _startDate;
      }
    });
  }

  Future<void> _chooseEndDate() async {
    final selected = await _pickDate(_endDate ?? _startDate);
    if (selected == null || !mounted) return;
    final normalized = DateUtils.dateOnly(selected);
    if (_startDate != null && normalized.isBefore(_startDate!)) {
      setState(() => _error = 'La date de fin doit être postérieure à la date de début.');
      return;
    }
    setState(() => _endDate = normalized);
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    final description = _descriptionController.text.trim();

    setState(() {
      _error = '';
      _successMessage = '';
    });

    if (_startDate == null || _endDate == null) {
      setState(() => _error = 'Choisissez la date de début et la date de fin.');
      return;
    }
    if (_endDate!.isBefore(_startDate!)) {
      setState(() => _error = 'La date de fin doit être postérieure à la date de début.');
      return;
    }
    if (description.length < 3) {
      setState(() => _error = 'Indiquez un motif contenant au moins 3 caractères.');
      return;
    }

    setState(() => _saving = true);
    try {
      await Api.postJson(
        '/courier/leaves',
        body: <String, dynamic>{
          'start_date': _dateKey(_startDate!),
          'end_date': _dateKey(_endDate!),
          'description_conge': description,
        },
      );

      if (!mounted) return;
      _descriptionController.clear();
      setState(() {
        _startDate = null;
        _endDate = null;
        _successMessage = 'La demande de congé a été envoyée à l’administrateur.';
      });
      await _loadRequests();
    } on ApiException catch (exception) {
      await _handleAuthenticationError(exception);
      if (!mounted || exception.statusCode == 401 || exception.statusCode == 403) {
        return;
      }
      setState(() => _error = exception.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  _StatusAppearance _statusAppearance(String status) {
    switch (status) {
      case 'approved':
        return const _StatusAppearance(
          label: 'Approuvée',
          color: _success,
          background: Color(0xFFEAF8EF),
          icon: Icons.check_circle_outline_rounded,
        );
      case 'denied':
        return const _StatusAppearance(
          label: 'Refusée',
          color: _danger,
          background: Color(0xFFFFECEC),
          icon: Icons.cancel_outlined,
        );
      default:
        return const _StatusAppearance(
          label: 'En attente',
          color: _amber,
          background: Color(0xFFFFF5DD),
          icon: Icons.schedule_rounded,
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final hasPending = _requests.any((item) => item['status'] == 'pending');

    return Scaffold(
      backgroundColor: isDark ? const Color(0xFF080E1A) : const Color(0xFFF2F4F9),
      appBar: AppBar(
        backgroundColor: _navy,
        foregroundColor: Colors.white,
        title: const Text('Mes congés'),
        actions: const [ThemeIconButton()],
      ),
      body: RefreshIndicator(
        onRefresh: _loadRequests,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(18, 18, 18, 32),
          children: [
            _buildInformationBanner(isDark),
            const SizedBox(height: 16),
            _buildRequestForm(isDark, hasPending),
            if (_successMessage.isNotEmpty) ...[
              const SizedBox(height: 14),
              _MessageBanner(
                message: _successMessage,
                icon: Icons.check_circle_outline_rounded,
                color: _success,
              ),
            ],
            if (_error.isNotEmpty) ...[
              const SizedBox(height: 14),
              _MessageBanner(
                message: _error,
                icon: Icons.error_outline_rounded,
                color: _danger,
              ),
            ],
            const SizedBox(height: 24),
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Historique des demandes',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900),
                  ),
                ),
                IconButton(
                  tooltip: 'Rafraîchir',
                  onPressed: _loading ? null : _loadRequests,
                  icon: const Icon(Icons.refresh_rounded),
                ),
              ],
            ),
            const SizedBox(height: 10),
            if (_loading)
              const Padding(
                padding: EdgeInsets.all(28),
                child: Center(child: CircularProgressIndicator(color: _amber)),
              )
            else if (_requests.isEmpty)
              _EmptyHistory(isDark: isDark)
            else
              ..._requests.map((request) => _buildHistoryCard(request, isDark)),
          ],
        ),
      ),
    );
  }

  Widget _buildInformationBanner(bool isDark) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: _amber.withOpacity(isDark ? 0.12 : 0.08),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: _amber.withOpacity(0.30)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.info_outline_rounded, color: _amber),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              'Une seule demande peut être en attente à la fois. '
              'L’administrateur acceptera ou refusera la demande.',
              style: TextStyle(
                color: isDark ? Colors.white70 : _navy.withOpacity(0.78),
                height: 1.45,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRequestForm(bool isDark, bool hasPending) {
    return Card(
      elevation: 0,
      color: isDark ? const Color(0xFF0F1B2D) : Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(22),
        side: BorderSide(
          color: isDark ? Colors.white.withOpacity(0.08) : const Color(0xFFE4E9F4),
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Nouvelle demande',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.w900),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: _DateField(
                    label: 'Date de début',
                    value: _startDate == null ? 'Choisir' : _formatDate(_startDate),
                    onTap: hasPending || _saving ? null : _chooseStartDate,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _DateField(
                    label: 'Date de fin',
                    value: _endDate == null ? 'Choisir' : _formatDate(_endDate),
                    onTap: hasPending || _saving ? null : _chooseEndDate,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _descriptionController,
              enabled: !hasPending && !_saving,
              minLines: 3,
              maxLines: 5,
              maxLength: 500,
              decoration: InputDecoration(
                labelText: 'Motif du congé',
                hintText: 'Expliquez brièvement votre demande...',
                prefixIcon: const Padding(
                  padding: EdgeInsets.only(bottom: 54),
                  child: Icon(Icons.notes_rounded, color: _amber),
                ),
                filled: true,
                fillColor: isDark
                    ? Colors.white.withOpacity(0.04)
                    : const Color(0xFFF6F8FD),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide.none,
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide(
                    color: isDark
                        ? Colors.white.withOpacity(0.08)
                        : const Color(0xFFE4E9F4),
                  ),
                ),
                focusedBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: const BorderSide(color: _amber, width: 1.7),
                ),
              ),
            ),
            if (hasPending) ...[
              const SizedBox(height: 4),
              const Text(
                'Une demande est déjà en attente. Vous pourrez en envoyer une nouvelle après son traitement.',
                style: TextStyle(color: _amber, fontWeight: FontWeight.w700, height: 1.4),
              ),
            ],
            const SizedBox(height: 12),
            SizedBox(
              height: 52,
              child: ElevatedButton.icon(
                onPressed: hasPending || _saving ? null : _submit,
                style: ElevatedButton.styleFrom(
                  backgroundColor: _navy,
                  foregroundColor: Colors.white,
                  disabledBackgroundColor: _navy.withOpacity(0.45),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                  elevation: 0,
                ),
                icon: _saving
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Icon(Icons.send_rounded),
                label: Text(
                  _saving ? 'Envoi...' : 'Envoyer la demande',
                  style: const TextStyle(fontWeight: FontWeight.w900),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHistoryCard(Map<String, dynamic> request, bool isDark) {
    final status = request['status']?.toString() ?? 'pending';
    final appearance = _statusAppearance(status);
    final denialReason = request['denial_reason']?.toString().trim() ?? '';
    final description = request['description_conge']?.toString().trim() ?? '-';

    return Card(
      elevation: 0,
      color: isDark ? const Color(0xFF0F1B2D) : Colors.white,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(
          color: isDark ? Colors.white.withOpacity(0.08) : const Color(0xFFE4E9F4),
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Du ${_formatDate(request['start_date'])} au ${_formatDate(request['end_date'])}',
                    style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: isDark
                        ? appearance.color.withOpacity(0.14)
                        : appearance.background,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: appearance.color.withOpacity(0.35)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(appearance.icon, size: 15, color: appearance.color),
                      const SizedBox(width: 5),
                      Text(
                        appearance.label,
                        style: TextStyle(
                          color: appearance.color,
                          fontSize: 12,
                          fontWeight: FontWeight.w900,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(description, style: const TextStyle(height: 1.45)),
            const SizedBox(height: 10),
            Text(
              'Demandée le ${_formatDate(request['requested_at'])}',
              style: TextStyle(
                fontSize: 12,
                color: isDark ? Colors.white54 : _navy.withOpacity(0.58),
              ),
            ),
            if (status == 'denied' && denialReason.isNotEmpty) ...[
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: _danger.withOpacity(0.08),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: _danger.withOpacity(0.28)),
                ),
                child: Text(
                  'Raison du refus : $denialReason',
                  style: const TextStyle(
                    color: _danger,
                    fontWeight: FontWeight.w700,
                    height: 1.4,
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _DateField extends StatelessWidget {
  const _DateField({
    required this.label,
    required this.value,
    required this.onTap,
  });

  final String label;
  final String value;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: label,
          prefixIcon: const Icon(Icons.calendar_month_rounded, color: _amber),
          filled: true,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: BorderSide.none,
          ),
        ),
        child: Text(
          value,
          style: TextStyle(
            fontWeight: FontWeight.w700,
            color: onTap == null ? Theme.of(context).disabledColor : null,
          ),
        ),
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({
    required this.message,
    required this.icon,
    required this.color,
  });

  final String message;
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: color.withOpacity(0.08),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withOpacity(0.30)),
      ),
      child: Row(
        children: [
          Icon(icon, color: color, size: 20),
          const SizedBox(width: 9),
          Expanded(
            child: Text(
              message,
              style: TextStyle(color: color, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyHistory extends StatelessWidget {
  const _EmptyHistory({required this.isDark});

  final bool isDark;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: isDark ? const Color(0xFF0F1B2D) : Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: isDark ? Colors.white.withOpacity(0.08) : const Color(0xFFE4E9F4),
        ),
      ),
      child: const Column(
        children: [
          Icon(Icons.event_available_outlined, color: _amber, size: 34),
          SizedBox(height: 10),
          Text(
            'Aucune demande de congé pour le moment.',
            textAlign: TextAlign.center,
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
        ],
      ),
    );
  }
}

class _StatusAppearance {
  const _StatusAppearance({
    required this.label,
    required this.color,
    required this.background,
    required this.icon,
  });

  final String label;
  final Color color;
  final Color background;
  final IconData icon;
}
