import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart' show defaultTargetPlatform, kIsWeb, TargetPlatform;
import 'package:http/http.dart' as http;

import 'storage.dart';

class ApiException implements Exception {
  const ApiException(this.status, this.message);

  final int status;
  final String message;

  int get statusCode => status;

  @override
  String toString() => message;
}

class Api {
  static const Duration _timeout = Duration(seconds: 20);
  static const String _baseFromDefine = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  static String get baseUrl {
    if (_baseFromDefine.trim().isNotEmpty) {
      return _baseFromDefine.trim().replaceAll(RegExp(r'/$'), '');
    }
    if (kIsWeb) return 'http://127.0.0.1:8000';
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  static Uri _uri(String path) {
    final normalized = path.startsWith('/') ? path : '/$path';
    return Uri.parse('$baseUrl$normalized');
  }

  static Future<Map<String, String>> _headers({required bool withAuth}) async {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (withAuth) {
      final token = await Storage.getToken();
      if (token != null && token.trim().isNotEmpty) {
        headers['Authorization'] = 'Bearer ${token.trim()}';
      }
    }
    return headers;
  }

  static String _message(http.Response response) {
    if (response.body.trim().isEmpty) return 'Erreur serveur';
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) {
        final detail = decoded['detail'];
        if (detail is String && detail.trim().isNotEmpty) return detail;
        if (detail is List && detail.isNotEmpty) {
          return detail.map((item) {
            if (item is Map && item['msg'] != null) return item['msg'].toString();
            return item.toString();
          }).join('\n');
        }
        final message = decoded['message'];
        if (message != null) return message.toString();
      }
    } catch (_) {
      // La réponse n'est pas du JSON.
    }
    return response.body;
  }

  static Map<String, dynamic> _decode(http.Response response) {
    if (response.statusCode >= 400) {
      throw ApiException(response.statusCode, _message(response));
    }
    if (response.body.trim().isEmpty) return <String, dynamic>{};
    final decoded = jsonDecode(response.body);
    if (decoded is Map<String, dynamic>) return decoded;
    return <String, dynamic>{'data': decoded};
  }

  static Future<Map<String, dynamic>> getJson(
    String path, {
    bool withAuth = true,
    Duration? timeout,
  }) async {
    try {
      final response = await http
          .get(_uri(path), headers: await _headers(withAuth: withAuth))
          .timeout(timeout ?? _timeout);
      return _decode(response);
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw const ApiException(408, 'Connexion expirée. Vérifiez le backend et le réseau.');
    } catch (_) {
      throw ApiException(0, 'Serveur inaccessible : $baseUrl');
    }
  }

  static Future<Map<String, dynamic>> postJson(
    String path, {
    required Map<String, dynamic> body,
    bool withAuth = true,
  }) async {
    try {
      final response = await http
          .post(
            _uri(path),
            headers: await _headers(withAuth: withAuth),
            body: jsonEncode(body),
          )
          .timeout(_timeout);
      return _decode(response);
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw const ApiException(408, 'Connexion expirée. Vérifiez le backend et le réseau.');
    } catch (_) {
      throw ApiException(0, 'Serveur inaccessible : $baseUrl');
    }
  }

  static Future<Map<String, dynamic>> patchJson(
    String path, {
    required Map<String, dynamic> body,
    bool withAuth = true,
  }) async {
    try {
      final response = await http
          .patch(
            _uri(path),
            headers: await _headers(withAuth: withAuth),
            body: jsonEncode(body),
          )
          .timeout(_timeout);
      return _decode(response);
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw const ApiException(408, 'Connexion expirée. Vérifiez le backend et le réseau.');
    } catch (_) {
      throw ApiException(0, 'Serveur inaccessible : $baseUrl');
    }
  }
}
