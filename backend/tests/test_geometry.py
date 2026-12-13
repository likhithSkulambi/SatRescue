"""Tests for spherical Earth visibility, look angles, footprint, and Haversine distances."""

import pytest

from app.services.geometry import (
    compute_footprint_polygon,
    compute_satellite_look_angles,
    haversine_distance_km,
)


def test_nadir_visibility_90_deg():
    look = compute_satellite_look_angles(
        sat_lat_deg=12.9716,
        sat_lon_deg=77.5946,
        sat_alt_km=780.0,
        ground_lat_deg=12.9716,
        ground_lon_deg=77.5946,
        min_elevation_deg=10.0,
    )
    assert look.elevation_deg == pytest.approx(90.0, abs=1e-2)
    assert look.slant_range_km == pytest.approx(780.0, abs=1e-2)
    assert look.operational_visible is True


def test_antipodal_and_far_terminal_not_visible():
    # Bengaluru vs Ladakh for a 780 km LEO parked over southern Karnataka
    look = compute_satellite_look_angles(
        sat_lat_deg=12.97,
        sat_lon_deg=77.59,
        sat_alt_km=780.0,
        ground_lat_deg=34.15,
        ground_lon_deg=77.57,
        min_elevation_deg=10.0,
    )
    assert look.elevation_deg < 10.0
    assert look.operational_visible is False


def test_haversine_bengaluru_to_madikeri():
    d = haversine_distance_km(12.9716, 77.5946, 12.4244, 75.7382)
    assert 200.0 < d < 225.0


def test_footprint_polygon_generation():
    fp = compute_footprint_polygon(13.0, 77.0, 780.0, min_elevation_deg=10.0)
    assert len(fp["polygon"]) == 73
    assert 1800.0 < fp["surface_radius_km"] < 2300.0
