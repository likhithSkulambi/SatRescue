"""Unit & Reference Verification Tests for Link Budget Mathematical Engine (Section 18)."""

import math
import pytest
from pydantic import ValidationError

from app.schemas import LinkParametersInput
from app.services.link_budget import (
    compute_fspl_db,
    compute_link_budget,
    compute_slant_range_km,
    dbw_to_watts,
    watts_to_dbw,
)


def _base_params(**overrides) -> LinkParametersInput:
    defaults = {
        "frequency_ghz": 1.621,
        "tx_power_watts": 1.5,
        "tx_antenna_gain_dbi": 0.0,
        "rx_antenna_gain_dbi": 14.0,
        "satellite_altitude_km": 780.0,
        "elevation_angle_deg": 30.0,
        "min_elevation_angle_deg": 10.0,
        "atmospheric_attenuation_db": 0.4,
        "rain_attenuation_db": 0.2,
        "polarization_loss_db": 0.5,
        "tx_feeder_loss_db": 0.5,
        "rx_feeder_loss_db": 1.0,
        "obstruction_loss_db": 2.0,
        "system_noise_temp_k": 500.0,
        "bandwidth_hz": 25000.0,
        "data_rate_bps": 9600.0,
        "required_eb_n0_db": 6.5,
        "receiver_sensitivity_dbw": -156.0,
    }
    defaults.update(overrides)
    return LinkParametersInput(**defaults)


def test_power_unit_conversion():
    assert watts_to_dbw(1.0) == pytest.approx(0.0, abs=1e-6)
    assert watts_to_dbw(10.0) == pytest.approx(10.0, abs=1e-6)
    assert watts_to_dbw(2.0) == pytest.approx(3.0103, abs=1e-3)
    assert dbw_to_watts(3.0103) == pytest.approx(2.0, abs=1e-3)


def test_reference_fspl_1_6ghz_1000km():
    """Section 18 reference: FSPL at 1.6 GHz and 1000 km should be approximately 156.53 dB."""
    fspl = compute_fspl_db(1.6, 1000.0)
    assert fspl == pytest.approx(156.53, abs=0.02)


def test_reference_slant_range_at_90_deg():
    """Section 18 reference: At elevation angle 90 degrees, slant range equals satellite altitude."""
    for alt in (550.0, 780.0, 8000.0, 35786.0):
        d = compute_slant_range_km(alt, 90.0)
        assert d == pytest.approx(alt, abs=1e-4)


def test_reference_propagation_delay_1000km():
    """Section 18 reference: Propagation delay over a 1000 km path should be approximately 3.34 ms."""
    res = compute_link_budget(_base_params(satellite_altitude_km=1000.0, elevation_angle_deg=90.0))
    assert res.slant_range_km == pytest.approx(1000.0, abs=1e-4)
    assert res.propagation_delay_ms == pytest.approx(3.3356, abs=0.01)


def test_reference_doubling_data_rate_reduces_eb_n0():
    """Section 18 reference: Doubling the data rate reduces Eb/N0 by approximately 3.01 dB."""
    res1 = compute_link_budget(_base_params(data_rate_bps=4800.0))
    res2 = compute_link_budget(_base_params(data_rate_bps=9600.0))
    diff = res1.eb_n0_db - res2.eb_n0_db
    assert diff == pytest.approx(3.0103, abs=0.01)


def test_eirp_received_power_noise_snr_margin():
    res = compute_link_budget(_base_params())
    expected_tx_dbw = 10.0 * math.log10(1.5)
    expected_eirp = expected_tx_dbw + 0.0 - 0.5
    assert res.eirp_dbw == pytest.approx(expected_eirp, abs=1e-3)
    expected_pr = expected_eirp + 14.0 - res.total_propagation_loss_db - 1.0
    assert res.received_power_dbw == pytest.approx(expected_pr, abs=1e-2)
    expected_noise = 10.0 * math.log10(1.380649e-23 * 500.0 * 25000.0)
    assert res.noise_power_dbw == pytest.approx(expected_noise, abs=1e-2)
    assert res.snr_db == pytest.approx(res.received_power_dbw - res.noise_power_dbw, abs=1e-2)
    assert res.link_margin_db == pytest.approx(res.eb_n0_db - 6.5, abs=1e-2)


def test_link_classification_success_marginal_failure():
    # Good / Excellent link
    good = compute_link_budget(_base_params(tx_power_watts=4.0, elevation_angle_deg=45.0))
    assert good.operational is True
    assert good.status in {"Good", "Excellent"}

    # Marginal link (0 to < 3 dB margin)
    marginal = compute_link_budget(_base_params(tx_power_watts=1.5, elevation_angle_deg=11.0, obstruction_loss_db=3.0))
    assert 0.0 <= marginal.link_margin_db < 3.0
    assert marginal.status == "Marginal"
    assert marginal.operational is True

    # Failed due to heavy obstruction / negative margin
    failed_margin = compute_link_budget(_base_params(obstruction_loss_db=18.0))
    assert failed_margin.link_margin_db < 0.0
    assert failed_margin.status == "Failed"
    assert failed_margin.operational is False

    # Failed due to elevation angle below minimum even if margin positive
    failed_elev = compute_link_budget(_base_params(elevation_angle_deg=5.0, min_elevation_angle_deg=10.0, tx_power_watts=10.0))
    assert failed_elev.status == "Failed"
    assert failed_elev.operational is False


def test_invalid_zero_negative_inputs_rejected():
    with pytest.raises(ValidationError):
        _base_params(frequency_ghz=0.0)
    with pytest.raises(ValidationError):
        _base_params(frequency_ghz=-1.6)
    with pytest.raises(ValidationError):
        _base_params(bandwidth_hz=0.0)
    with pytest.raises(ValidationError):
        _base_params(bandwidth_hz=-5000.0)
    with pytest.raises(ValidationError):
        _base_params(tx_power_watts=0.0)
    with pytest.raises(ValidationError):
        _base_params(system_noise_temp_k=-10.0)
