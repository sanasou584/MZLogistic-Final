import 'package:flutter/material.dart';

import '../core/api.dart';
import '../core/storage.dart';

const _navy = Color(0xFF1A2B4A);
const _amber = Color(0xFFF59E0B);

class BootScreen extends StatefulWidget {
  const BootScreen({super.key});

  @override
  State<BootScreen> createState() => _BootScreenState();
}

class _BootScreenState extends State<BootScreen> {
  @override
  void initState() {
    super.initState();
    _boot();
  }

  Future<void> _boot() async {
    await Future<void>.delayed(const Duration(milliseconds: 900));
    final token = await Storage.getToken();
    if (!mounted) return;

    if (token == null || token.trim().isEmpty) {
      Navigator.pushNamedAndRemoveUntil(context, '/home', (_) => false);
      return;
    }

    try {
      await Api.getJson('/auth/me');
      if (!mounted) return;
      Navigator.pushNamedAndRemoveUntil(context, '/dashboard', (_) => false);
    } on ApiException catch (error) {
      if (error.statusCode == 401 || error.statusCode == 403) {
        await Storage.clearToken();
      }
      if (!mounted) return;
      Navigator.pushNamedAndRemoveUntil(context, '/login', (_) => false,
          arguments: error.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      backgroundColor: _navy,
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircleAvatar(
              radius: 42,
              backgroundColor: _amber,
              child: Icon(Icons.local_shipping_rounded, color: _navy, size: 42),
            ),
            SizedBox(height: 20),
            Text(
              'MZ Livreur',
              style: TextStyle(
                color: Colors.white,
                fontSize: 28,
                fontWeight: FontWeight.w900,
              ),
            ),
            SizedBox(height: 18),
            SizedBox(
              width: 28,
              height: 28,
              child: CircularProgressIndicator(
                strokeWidth: 3,
                color: _amber,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
