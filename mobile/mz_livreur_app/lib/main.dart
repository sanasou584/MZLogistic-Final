import 'package:flutter/material.dart';

import 'screens/boot.dart';
import 'screens/conges.dart';
import 'screens/dashboard.dart';
import 'screens/forgot_password.dart';
import 'screens/home.dart';
import 'screens/login.dart';
import 'screens/profile.dart';
import 'screens/planification.dart';
import 'screens/colis_affectes.dart';
import 'screens/reset_password.dart';
import 'screens/register.dart';
import 'screens/verify_otp.dart';
import 'theme/app_theme.dart';
import 'theme/theme_controller.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final themeController = ThemeController();
  await themeController.load();
  runApp(MzLivreurApp(themeController: themeController));
}

class MzLivreurApp extends StatelessWidget {
  const MzLivreurApp({super.key, required this.themeController});

  final ThemeController themeController;

  @override
  Widget build(BuildContext context) {
    return ThemeControllerScope(
      controller: themeController,
      child: AnimatedBuilder(
        animation: themeController,
        builder: (context, _) {
          return MaterialApp(
            debugShowCheckedModeBanner: false,
            title: 'MZ Livreur',
            theme: AppTheme.light(),
            darkTheme: AppTheme.dark(),
            themeMode: themeController.mode,
            initialRoute: '/boot',
            routes: {
              '/boot': (_) => const BootScreen(),
              '/home': (_) => const HomeScreen(),
              '/login': (_) => const LoginScreen(),
              '/register': (_) => const RegisterScreen(),
              '/forgot-password': (_) => const ForgotPasswordScreen(),
              '/verify-otp': (_) => const VerifyOtpScreen(),
              '/reset-password': (_) => const ResetPasswordScreen(),
              '/dashboard': (_) => const DashboardScreen(),
              '/profile': (_) => const ProfileScreen(),
              '/conges': (_) => const CongesScreen(),
              '/planification': (_) => const PlanificationScreen(),
              '/colis-affectes': (_) => const ColisAffectesScreen(),
            },
            onUnknownRoute: (_) => MaterialPageRoute(
              builder: (_) => const HomeScreen(),
            ),
          );
        },
      ),
    );
  }
}
