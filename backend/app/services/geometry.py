"""Spherical Earth Geometry, Satellite Visibility, Footprint, Haversine, and Simplified Orbit Motion."""

import math
from dataclasses import dataclass

from app.config import EARTH_MU_KM3_S2, EARTH_RADIUS_KM, EARTH_ROTATION_RAD_S


@dataclass
class LookAngles:
    """Geometric satellite look angles from a ground terminal."""

    central_angle_deg: float
    ground_distance_km: float
    elevation_deg: float
    azimuth_deg: float
    slant_range_km: float
    visible_above_horizon: bool
    operational_visible: bool


def haversine_distance_km(lat1_deg: float, lon1_deg: float, lat2_deg: float, lon2_deg: float) -> float:
    """Calculate great-circle surface distance in km between two coordinates using Haversine formula.

    Note: This represents straight-line geodesic distance on a spherical Earth, not navigable road distance.
    """
    phi1 = math.radians(lat1_deg)
    phi2 = math.radians(lat2_deg)
    d_phi = math.radians(lat2_deg - lat1_deg)
    d_lam = math.radians(lon2_deg - lon1_deg)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lam / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_KM * c


def compute_satellite_look_angles(
    sat_lat_deg: float,
    sat_lon_deg: float,
    sat_alt_km: float,
    ground_lat_deg: float,
    ground_lon_deg: float,
    min_elevation_deg: float = 10.0,
) -> LookAngles:
    """Compute exact spherical-Earth elevation, azimuth, and slant range from ground terminal to satellite."""
    r = EARTH_RADIUS_KM
    rs = r + sat_alt_km

    phi_s = math.radians(sat_lat_deg)
    lam_s = math.radians(sat_lon_deg)
    phi_g = math.radians(ground_lat_deg)
    lam_g = math.radians(ground_lon_deg)
    d_lam = lam_s - lam_g

    cos_gamma = math.sin(phi_s) * math.sin(phi_g) + math.cos(phi_s) * math.cos(phi_g) * math.cos(d_lam)
    cos_gamma = max(-1.0, min(1.0, cos_gamma))
    gamma = math.acos(cos_gamma)
    sin_gamma = math.sin(gamma)

    # Slant range via Law of Cosines on triangle (Earth center, Ground, Satellite)
    slant_range_km = math.sqrt(max(0.0, r ** 2 + rs ** 2 - 2.0 * r * rs * cos_gamma))

    # Elevation angle E: tan(E) = (rs * cos(gamma) - r) / (rs * sin(gamma))
    if sin_gamma < 1e-12:
        elevation_deg = 90.0 if cos_gamma > 0 else -90.0
    else:
        elevation_deg = math.degrees(math.atan2(rs * cos_gamma - r, rs * sin_gamma))

    # Azimuth from ground terminal toward sub-satellite point (degrees clockwise from North)
    y = math.sin(d_lam) * math.cos(phi_s)
    x = math.cos(phi_g) * math.sin(phi_s) - math.sin(phi_g) * math.cos(phi_s) * math.cos(d_lam)
    azimuth_deg = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0

    visible_above_horizon = elevation_deg >= 0.0
    operational_visible = elevation_deg >= min_elevation_deg

    return LookAngles(
        central_angle_deg=round(math.degrees(gamma), 4),
        ground_distance_km=round(r * gamma, 3),
        elevation_deg=round(elevation_deg, 4),
        azimuth_deg=round(azimuth_deg, 2),
        slant_range_km=round(slant_range_km, 4),
        visible_above_horizon=visible_above_horizon,
        operational_visible=operational_visible,
    )


def max_coverage_central_angle_rad(sat_alt_km: float, min_elevation_deg: float) -> float:
    """Compute maximum Earth central angle (radians) for a given minimum elevation angle."""
    r = EARTH_RADIUS_KM
    e_rad = math.radians(max(0.0, min(89.9, min_elevation_deg)))
    ratio = (r / (r + sat_alt_km)) * math.cos(e_rad)
    ratio = max(-1.0, min(1.0, ratio))
    return max(0.0, math.acos(ratio) - e_rad)


def compute_footprint_polygon(
    sat_lat_deg: float,
    sat_lon_deg: float,
    sat_alt_km: float,
    min_elevation_deg: float = 10.0,
    num_points: int = 72,
) -> dict:
    """Compute spherical-Earth satellite coverage footprint boundary points and surface radius."""
    gamma_max = max_coverage_central_angle_rad(sat_alt_km, min_elevation_deg)
    surface_radius_km = EARTH_RADIUS_KM * gamma_max

    phi1 = math.radians(sat_lat_deg)
    lam1 = math.radians(sat_lon_deg)

    points: list[list[float]] = []
    for i in range(num_points + 1):
        bearing = 2.0 * math.pi * (i / num_points)
        sin_phi2 = math.sin(phi1) * math.cos(gamma_max) + math.cos(phi1) * math.sin(gamma_max) * math.cos(bearing)
        sin_phi2 = max(-1.0, min(1.0, sin_phi2))
        phi2 = math.asin(sin_phi2)

        y = math.sin(bearing) * math.sin(gamma_max) * math.cos(phi1)
        x = math.cos(gamma_max) - math.sin(phi1) * math.sin(phi2)
        lam2 = lam1 + math.atan2(y, x)
        lon_deg = ((math.degrees(lam2) + 540.0) % 360.0) - 180.0
        points.append([round(math.degrees(phi2), 4), round(lon_deg, 4)])

    return {
        "central_angle_deg": round(math.degrees(gamma_max), 3),
        "surface_radius_km": round(surface_radius_km, 2),
        "polygon": points,
    }


def orbital_period_seconds(altitude_km: float) -> float:
    """Keplerian circular orbital period T = 2 * pi * sqrt((R + h)^3 / mu)."""
    a = EARTH_RADIUS_KM + altitude_km
    return 2.0 * math.pi * math.sqrt((a ** 3) / EARTH_MU_KM3_S2)


def advance_simplified_orbit(
    *,
    orbit_type: str,
    altitude_km: float,
    inclination_deg: float,
    initial_lat_deg: float,
    initial_lon_deg: float,
    current_phase_deg: float,
    dt_seconds: float,
    total_elapsed_seconds: float,
) -> tuple[float, float, float]:
    """Propagate sub-satellite coordinates using a simplified circular Keplerian ground-track model.

    Clearly distinguished from precision SGP4/SDP4 perturbation propagation.
    Returns (new_lat_deg, new_lon_deg, new_phase_deg).
    """
    if dt_seconds <= 0:
        return initial_lat_deg, initial_lon_deg, current_phase_deg

    # For GEO satellites at ~35,786 km, orbital angular speed matches Earth rotation rate
    if orbit_type.upper() == "GEO" and abs(altitude_km - 35786.0) <= 500.0:
        # Small figure-8 analytical libration if inclination > 0
        period = orbital_period_seconds(altitude_km)
        omega = 2.0 * math.pi / period
        new_phase_deg = (current_phase_deg + math.degrees(omega * dt_seconds)) % 360.0
        incl_rad = math.radians(min(inclination_deg, 15.0))
        phase_rad = math.radians(new_phase_deg)
        lat = initial_lat_deg + math.degrees(incl_rad) * math.sin(phase_rad) * 0.5
        lat = max(-85.0, min(85.0, lat))
        lon = initial_lon_deg - 0.5 * math.degrees(incl_rad) * math.sin(2.0 * phase_rad)
        lon = ((lon + 540.0) % 360.0) - 180.0
        return round(lat, 4), round(lon, 4), round(new_phase_deg, 4)

    period = orbital_period_seconds(altitude_km)
    omega = 2.0 * math.pi / period  # rad/s
    d_phase_deg = math.degrees(omega * dt_seconds)
    new_phase_deg = (current_phase_deg + d_phase_deg) % 360.0

    # Ensure t=0 starts smoothly at (initial_lat_deg, initial_lon_deg)
    incl_eff_deg = max(1.0, min(179.0, inclination_deg))
    incl_rad = math.radians(incl_eff_deg)
    max_lat_rad = math.pi / 2.0 - abs(math.pi / 2.0 - incl_rad)
    clamped_init_lat = max(-math.degrees(max_lat_rad) * 0.98, min(math.degrees(max_lat_rad) * 0.98, initial_lat_deg))

    # Phase offset so phase=0 aligns with initial latitude
    sin_u0 = math.sin(math.radians(clamped_init_lat)) / max(1e-6, math.sin(incl_rad))
    sin_u0 = max(-1.0, min(1.0, sin_u0))
    u0 = math.asin(sin_u0)
    u = u0 + math.radians(new_phase_deg)

    lat_rad = math.asin(max(-1.0, min(1.0, math.sin(incl_rad) * math.sin(u))))
    lon0_offset = math.degrees(math.atan2(math.cos(incl_rad) * math.sin(u0), math.cos(u0)))
    lon_track = math.degrees(math.atan2(math.cos(incl_rad) * math.sin(u), math.cos(u))) - lon0_offset
    earth_rot_deg = math.degrees(EARTH_ROTATION_RAD_S * total_elapsed_seconds)

    new_lon = ((initial_lon_deg + lon_track - earth_rot_deg + 540.0) % 360.0) - 180.0
    return round(math.degrees(lat_rad), 4), round(new_lon, 4), round(new_phase_deg, 4)
