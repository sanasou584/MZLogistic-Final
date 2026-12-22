import 'package:flutter/material.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../core/api.dart';

const _routeGreen = Color(0xFF16A34A);
const _stopGreen = Color(0xFF10B981);
const _depotAmber = Color(0xFFF59E0B);

class PlanningGoogleMap extends StatefulWidget {
  const PlanningGoogleMap({super.key, required this.route, this.height = 360});

  final Map<String, dynamic> route;
  final double height;

  @override
  State<PlanningGoogleMap> createState() => _PlanningGoogleMapState();
}

class _PlanningGoogleMapState extends State<PlanningGoogleMap> {
  GoogleMapController? _controller;
  List<LatLng> _roadPath = const [];
  bool _loadingRoad = false;
  String _roadError = '';
  double? _roadDistanceKm;
  double? _roadDurationMinutes;

  double? _number(dynamic value) => double.tryParse(value?.toString() ?? '');

  int? get _routeId => int.tryParse(widget.route['id']?.toString() ?? '');

  List<_RoutePoint> get _points {
    final points = <_RoutePoint>[];
    final depotLat = _number(widget.route['depot_latitude']);
    final depotLng = _number(widget.route['depot_longitude']);
    if (depotLat != null && depotLng != null) {
      points.add(_RoutePoint(
        position: LatLng(depotLat, depotLng),
        id: 'depot',
        label: 'D',
        title: widget.route['depot_label']?.toString() ?? 'Dépôt',
        snippet: 'Départ de la tournée',
        depot: true,
      ));
    }

    final rawStops = widget.route['stops'];
    if (rawStops is List) {
      for (var index = 0; index < rawStops.length; index++) {
        final raw = rawStops[index];
        if (raw is! Map) continue;
        final stop = Map<String, dynamic>.from(raw);
        final lat = _number(stop['latitude']);
        final lng = _number(stop['longitude']);
        if (lat == null || lng == null) continue;
        final order = stop['order'] ?? index + 1;
        points.add(_RoutePoint(
          position: LatLng(lat, lng),
          id: 'stop_$order',
          label: '$order',
          title: 'Arrêt $order · ${stop['tracking_number'] ?? 'Colis'}',
          snippet: stop['address']?.toString() ?? '-',
          depot: false,
        ));
      }
    }

    return points;
  }

  @override
  void initState() {
    super.initState();
    _loadRoadRoute();
  }

  @override
  void didUpdateWidget(covariant PlanningGoogleMap oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.route['id']?.toString() != widget.route['id']?.toString()) {
      _roadPath = const [];
      _roadError = '';
      _roadDistanceKm = null;
      _roadDurationMinutes = null;
      _loadRoadRoute();
    }
  }

  Future<void> _loadRoadRoute() async {
    final routeId = _routeId;
    if (routeId == null) return;
    setState(() {
      _loadingRoad = true;
      _roadError = '';
    });

    try {
      final response = await Api.getJson(
        '/courier/tournees/$routeId/road-route',
        timeout: const Duration(seconds: 90),
      );
      final rawPath = response['road_path'];
      final path = <LatLng>[];
      if (rawPath is List) {
        for (final raw in rawPath) {
          if (raw is! Map) continue;
          final point = Map<String, dynamic>.from(raw);
          final lat = _number(point['lat']);
          final lng = _number(point['lng']);
          if (lat != null && lng != null) path.add(LatLng(lat, lng));
        }
      }
      if (path.length < 2) {
        throw const ApiException(503, 'OSRM n’a renvoyé aucun trajet routier.');
      }
      if (!mounted) return;
      setState(() {
        _roadPath = path;
        _roadDistanceKm = _number(response['road_distance_km']);
        _roadDurationMinutes = _number(response['road_duration_minutes']);
        final fallback = int.tryParse(response['fallback_segments']?.toString() ?? '') ?? 0;
        if (fallback > 0) {
          _roadError = '$fallback segment(s) utilisent un raccord de secours.';
        }
      });
      await _fit(path);
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() => _roadError = error.message);
    } catch (_) {
      if (!mounted) return;
      setState(() => _roadError = 'Impossible de calculer le trajet routier OSRM.');
    } finally {
      if (mounted) setState(() => _loadingRoad = false);
    }
  }

  Set<Marker> _markers(List<_RoutePoint> points) {
    return points
        .map((point) => Marker(
              markerId: MarkerId(point.id),
              position: point.position,
              infoWindow: InfoWindow(title: point.title, snippet: point.snippet),
              icon: BitmapDescriptor.defaultMarkerWithHue(
                point.depot ? BitmapDescriptor.hueOrange : BitmapDescriptor.hueGreen,
              ),
            ))
        .toSet();
  }

  LatLngBounds _boundsFromLatLng(List<LatLng> points) {
    var minLat = points.first.latitude;
    var maxLat = minLat;
    var minLng = points.first.longitude;
    var maxLng = minLng;
    for (final point in points.skip(1)) {
      minLat = point.latitude < minLat ? point.latitude : minLat;
      maxLat = point.latitude > maxLat ? point.latitude : maxLat;
      minLng = point.longitude < minLng ? point.longitude : minLng;
      maxLng = point.longitude > maxLng ? point.longitude : maxLng;
    }
    if ((maxLat - minLat).abs() < 0.0005) {
      minLat -= 0.001;
      maxLat += 0.001;
    }
    if ((maxLng - minLng).abs() < 0.0005) {
      minLng -= 0.001;
      maxLng += 0.001;
    }
    return LatLngBounds(
      southwest: LatLng(minLat, minLng),
      northeast: LatLng(maxLat, maxLng),
    );
  }

  Future<void> _fit(List<LatLng> path) async {
    final controller = _controller;
    if (controller == null || path.isEmpty) return;
    await Future<void>.delayed(const Duration(milliseconds: 220));
    if (!mounted) return;
    if (path.length == 1) {
      await controller.animateCamera(CameraUpdate.newLatLngZoom(path.first, 15));
      return;
    }
    await controller.animateCamera(CameraUpdate.newLatLngBounds(_boundsFromLatLng(path), 46));
  }

  @override
  Widget build(BuildContext context) {
    final points = _points;
    if (points.isEmpty) {
      return Container(
        height: 120,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: Theme.of(context).brightness == Brightness.dark
              ? Colors.white.withOpacity(0.04)
              : const Color(0xFFF8FAFC),
          borderRadius: BorderRadius.circular(16),
        ),
        child: const Text('Coordonnées GPS insuffisantes pour afficher Google Maps.'),
      );
    }

    final initial = points.first.position;
    return ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: SizedBox(
        height: widget.height,
        child: Stack(
          children: [
            GoogleMap(
              initialCameraPosition: CameraPosition(target: initial, zoom: 11),
              markers: _markers(points),
              polylines: {
                if (_roadPath.length > 1)
                  Polyline(
                    polylineId: const PolylineId('osrm_road_route'),
                    points: _roadPath,
                    width: 6,
                    color: _routeGreen,
                    geodesic: false,
                    startCap: Cap.roundCap,
                    endCap: Cap.roundCap,
                  ),
              },
              myLocationEnabled: false,
              myLocationButtonEnabled: false,
              trafficEnabled: false,
              compassEnabled: true,
              mapToolbarEnabled: false,
              zoomControlsEnabled: false,
              onMapCreated: (controller) {
                _controller = controller;
                final fitPath = _roadPath.isNotEmpty
                    ? _roadPath
                    : points.map((point) => point.position).toList(growable: false);
                _fit(fitPath);
              },
            ),
            if (_loadingRoad)
              Positioned(
                top: 12,
                left: 12,
                right: 12,
                child: _MapBanner(
                  color: const Color(0xE61E293B),
                  icon: const SizedBox(
                    width: 15,
                    height: 15,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  ),
                  text: 'Calcul du trajet routier OSRM…',
                ),
              ),
            if (!_loadingRoad && _roadError.isNotEmpty)
              Positioned(
                top: 12,
                left: 12,
                right: 12,
                child: _MapBanner(
                  color: const Color(0xE6B91C1C),
                  icon: const Icon(Icons.warning_amber_rounded, size: 17, color: Colors.white),
                  text: _roadError,
                ),
              ),
            if (_roadPath.length > 1)
              Positioned(
                right: 10,
                bottom: 55,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.94),
                    borderRadius: BorderRadius.circular(10),
                    boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 8)],
                  ),
                  child: Text(
                    [
                      if (_roadDistanceKm != null) '${_roadDistanceKm!.toStringAsFixed(1)} km',
                      if (_roadDurationMinutes != null) '≈ ${_roadDurationMinutes!.round()} min',
                    ].join(' · '),
                    style: const TextStyle(fontSize: 11, color: Color(0xFF0F172A), fontWeight: FontWeight.w900),
                  ),
                ),
              ),
            Positioned(
              left: 10,
              right: 10,
              bottom: 10,
              child: IgnorePointer(
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.94),
                    borderRadius: BorderRadius.circular(10),
                    boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 8)],
                  ),
                  child: const Row(
                    children: [
                      Icon(Icons.circle, size: 10, color: _depotAmber),
                      SizedBox(width: 5),
                      Text('Dépôt', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                      SizedBox(width: 12),
                      Icon(Icons.circle, size: 10, color: _stopGreen),
                      SizedBox(width: 5),
                      Text('Arrêts', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                      SizedBox(width: 12),
                      Icon(Icons.route_rounded, size: 13, color: _routeGreen),
                      SizedBox(width: 4),
                      Text('Route', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                      Spacer(),
                      Text('Sans tracking', style: TextStyle(fontSize: 10, color: Color(0xFF64748B))),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }
}

class _MapBanner extends StatelessWidget {
  const _MapBanner({required this.color, required this.icon, required this.text});

  final Color color;
  final Widget icon;
  final String text;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
        decoration: BoxDecoration(
          color: color,
          borderRadius: BorderRadius.circular(12),
          boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 9)],
        ),
        child: Row(
          children: [
            icon,
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                text,
                style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w800),
              ),
            ),
          ],
        ),
      );
}

class ParcelGoogleMap extends StatelessWidget {
  const ParcelGoogleMap({super.key, required this.parcel, this.height = 300});

  final Map<String, dynamic> parcel;
  final double height;

  double? _number(dynamic value) => double.tryParse(value?.toString() ?? '');

  @override
  Widget build(BuildContext context) {
    final lat = _number(parcel['latitude']);
    final lng = _number(parcel['longitude']);
    if (lat == null || lng == null) {
      return const SizedBox(
        height: 110,
        child: Center(child: Text('Coordonnées GPS du colis indisponibles.')),
      );
    }
    final position = LatLng(lat, lng);
    return ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: SizedBox(
        height: height,
        child: GoogleMap(
          initialCameraPosition: CameraPosition(target: position, zoom: 15.5),
          markers: {
            Marker(
              markerId: MarkerId('parcel_${parcel['parcel_id'] ?? 'selected'}'),
              position: position,
              infoWindow: InfoWindow(
                title: parcel['tracking_number']?.toString() ?? 'Colis affecté',
                snippet: parcel['address']?.toString() ?? '-',
              ),
            ),
          },
          myLocationEnabled: false,
          myLocationButtonEnabled: false,
          mapToolbarEnabled: false,
          zoomControlsEnabled: false,
          trafficEnabled: false,
        ),
      ),
    );
  }
}

class _RoutePoint {
  const _RoutePoint({
    required this.position,
    required this.id,
    required this.label,
    required this.title,
    required this.snippet,
    required this.depot,
  });

  final LatLng position;
  final String id;
  final String label;
  final String title;
  final String snippet;
  final bool depot;
}
