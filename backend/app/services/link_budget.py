"""Engineering Satellite Link Budget Calculation Engine (ITU-R P.525 / Satellite System Design)."""

import math
import numpy as np

from app.config import BOLTZMANN_K_J_K, EARTH_RADIUS_KM, SPEED_OF_LIGHT_M_S
from app.schemas import (
    FormulaStep,
    FormulaVariable,
    LinkCalculationResult,
    LinkParametersInput,
    MultiHopLinkBudgetRequest,
    MultiHopLinkBudgetResponse,
    OrbitComparisonRequest,
    SweepRequest,
    WaterfallItem,
)


def watts_to_dbw(power_watts: float) -> float:
    """Convert linear transmitter power in Watts to dBW."""
    if power_watts <= 0:
        raise ValueError("Transmitter power in Watts must be strictly positive.")
    return 10.0 * math.log10(power_watts)


def dbw_to_watts(power_dbw: float) -> float:
    """Convert power in dBW to linear Watts."""
    return 10.0 ** (power_dbw / 10.0)


def compute_slant_range_km(altitude_km: float, elevation_angle_deg: float) -> float:
    """Compute satellite slant range d in km using spherical Earth geometry.

    Formula: d = sqrt((R + h)^2 - R^2 cos^2(E)) - R sin(E)
    """
    if altitude_km <= 0:
        raise ValueError("Satellite altitude must be positive.")
    if not (0.0 <= elevation_angle_deg <= 90.0):
        raise ValueError("Elevation angle must be between 0 and 90 degrees.")
    r = EARTH_RADIUS_KM
    h = altitude_km
    e_rad = math.radians(elevation_angle_deg)
    cos_e = math.cos(e_rad)
    sin_e = math.sin(e_rad)
    under_root = (r + h) ** 2 - (r ** 2) * (cos_e ** 2)
    return math.sqrt(max(0.0, under_root)) - r * sin_e


def compute_fspl_db(frequency_ghz: float, distance_km: float) -> float:
    """Compute Free Space Path Loss in dB (ITU-R P.525).

    Formula: FSPL = 92.45 + 20 log10(f_GHz) + 20 log10(d_km)
    """
    if frequency_ghz <= 0:
        raise ValueError("Frequency must be strictly positive.")
    if distance_km <= 0:
        raise ValueError("Slant range distance must be strictly positive.")
    return 92.45 + 20.0 * math.log10(frequency_ghz) + 20.0 * math.log10(distance_km)


def compute_link_budget(params: LinkParametersInput) -> LinkCalculationResult:
    """Execute complete directional link budget math and generate formula explanations."""
    # 1. Power unit resolution without mixing linear and logarithmic domains
    if params.tx_power_watts is not None:
        tx_watts = float(params.tx_power_watts)
        tx_dbw = watts_to_dbw(tx_watts)
    else:
        assert params.tx_power_dbw is not None
        tx_dbw = float(params.tx_power_dbw)
        tx_watts = dbw_to_watts(tx_dbw)

    # 2. Slant range
    slant_range_km = compute_slant_range_km(params.satellite_altitude_km, params.elevation_angle_deg)

    # 3. Effective Isotropic Radiated Power (EIRP)
    eirp_dbw = tx_dbw + params.tx_antenna_gain_dbi - params.tx_feeder_loss_db

    # 4. Free Space Path Loss (FSPL)
    fspl_db = compute_fspl_db(params.frequency_ghz, slant_range_km)

    # 5. Total propagation loss
    total_prop_loss_db = (
        fspl_db
        + params.atmospheric_attenuation_db
        + params.rain_attenuation_db
        + params.polarization_loss_db
        + params.obstruction_loss_db
    )

    # 6. Received signal power
    received_power_dbw = eirp_dbw + params.rx_antenna_gain_dbi - total_prop_loss_db - params.rx_feeder_loss_db
    received_power_dbm = received_power_dbw + 30.0

    # 7. Thermal noise power
    noise_power_dbw = 10.0 * math.log10(BOLTZMANN_K_J_K * params.system_noise_temp_k * params.bandwidth_hz)

    # 8. Signal-to-noise ratio (SNR)
    snr_db = received_power_dbw - noise_power_dbw

    # 9. Carrier-to-noise density ratio (C/N0)
    k_t_dbw_hz = 10.0 * math.log10(BOLTZMANN_K_J_K * params.system_noise_temp_k)
    cn0_db_hz = received_power_dbw - k_t_dbw_hz

    # 10. Energy per bit to noise density ratio (Eb/N0)
    eb_n0_db = cn0_db_hz - 10.0 * math.log10(params.data_rate_bps)

    # 11. Link margin
    link_margin_db = eb_n0_db - params.required_eb_n0_db

    # 12. Propagation delay
    propagation_delay_s = (slant_range_km * 1000.0) / SPEED_OF_LIGHT_M_S
    propagation_delay_ms = propagation_delay_s * 1000.0

    # 13. Receiver figure of merit (G/T)
    g_over_t_db_k = params.rx_antenna_gain_dbi - 10.0 * math.log10(params.system_noise_temp_k)

    # Sensitivity margin
    sensitivity_margin_db = received_power_dbw - params.receiver_sensitivity_dbw

    # Operational classification checks
    failure_reasons: list[str] = []
    if not params.is_visible:
        failure_reasons.append("Satellite is not geometrically visible above the terminal horizon.")
    if params.elevation_angle_deg < params.min_elevation_angle_deg:
        failure_reasons.append(
            f"Elevation angle ({params.elevation_angle_deg:.2f}°) is below minimum threshold ({params.min_elevation_angle_deg:.2f}°)."
        )
    if sensitivity_margin_db < 0.0:
        failure_reasons.append(
            f"Received power ({received_power_dbw:.2f} dBW) is below receiver sensitivity ({params.receiver_sensitivity_dbw:.2f} dBW)."
        )
    if link_margin_db < params.margin_marginal_db:
        failure_reasons.append(
            f"Link margin ({link_margin_db:.2f} dB) is below decoding threshold ({params.margin_marginal_db:.2f} dB)."
        )

    operational = len(failure_reasons) == 0
    if not operational:
        status = "Failed"
    elif link_margin_db >= params.margin_excellent_db:
        status = "Excellent"
    elif link_margin_db >= params.margin_good_db:
        status = "Good"
    else:
        status = "Marginal"

    # Build waterfall breakdown
    waterfall = _build_waterfall(params, tx_dbw, fspl_db, received_power_dbw)

    # Build academic viva formula steps
    formula_steps = _build_formula_steps(
        params=params,
        tx_watts=tx_watts,
        tx_dbw=tx_dbw,
        slant_range_km=slant_range_km,
        eirp_dbw=eirp_dbw,
        fspl_db=fspl_db,
        total_prop_loss_db=total_prop_loss_db,
        received_power_dbw=received_power_dbw,
        noise_power_dbw=noise_power_dbw,
        snr_db=snr_db,
        k_t_dbw_hz=k_t_dbw_hz,
        cn0_db_hz=cn0_db_hz,
        eb_n0_db=eb_n0_db,
        link_margin_db=link_margin_db,
        propagation_delay_s=propagation_delay_s,
        propagation_delay_ms=propagation_delay_ms,
        g_over_t_db_k=g_over_t_db_k,
        status=status,
    )

    return LinkCalculationResult(
        tx_power_watts=round(tx_watts, 6),
        tx_power_dbw=round(tx_dbw, 4),
        slant_range_km=round(slant_range_km, 4),
        eirp_dbw=round(eirp_dbw, 4),
        fspl_db=round(fspl_db, 4),
        total_propagation_loss_db=round(total_prop_loss_db, 4),
        received_power_dbw=round(received_power_dbw, 4),
        received_power_dbm=round(received_power_dbm, 4),
        noise_power_dbw=round(noise_power_dbw, 4),
        snr_db=round(snr_db, 4),
        cn0_db_hz=round(cn0_db_hz, 4),
        eb_n0_db=round(eb_n0_db, 4),
        g_over_t_db_k=round(g_over_t_db_k, 4),
        link_margin_db=round(link_margin_db, 4),
        sensitivity_margin_db=round(sensitivity_margin_db, 4),
        propagation_delay_s=round(propagation_delay_s, 6),
        propagation_delay_ms=round(propagation_delay_ms, 4),
        status=status,
        operational=operational,
        failure_reasons=failure_reasons,
        waterfall=waterfall,
        formula_steps=formula_steps,
    )


def _build_waterfall(
    params: LinkParametersInput, tx_dbw: float, fspl_db: float, received_power_dbw: float
) -> list[WaterfallItem]:
    items: list[WaterfallItem] = []
    running = tx_dbw
    items.append(WaterfallItem(label="Tx Power (Ptx)", delta_db=round(tx_dbw, 3), cumulative_dbw=round(running, 3), kind="start"))

    steps: list[tuple[str, float, str]] = [
        ("Tx Antenna Gain (Gtx)", params.tx_antenna_gain_dbi, "gain" if params.tx_antenna_gain_dbi >= 0 else "loss"),
        ("Tx Feeder Loss (Ltx)", -params.tx_feeder_loss_db, "loss"),
        ("Rx Antenna Gain (Grx)", params.rx_antenna_gain_dbi, "gain" if params.rx_antenna_gain_dbi >= 0 else "loss"),
        ("Free Space Path Loss", -fspl_db, "loss"),
        ("Atmospheric Loss", -params.atmospheric_attenuation_db, "loss"),
        ("Rain Attenuation", -params.rain_attenuation_db, "loss"),
        ("Polarization Loss", -params.polarization_loss_db, "loss"),
        ("Obstruction/Shadowing", -params.obstruction_loss_db, "loss"),
        ("Rx Feeder Loss (Lrx)", -params.rx_feeder_loss_db, "loss"),
    ]
    for label, delta, kind in steps:
        running += delta
        items.append(
            WaterfallItem(
                label=label,
                delta_db=round(delta, 3),
                cumulative_dbw=round(running, 3),
                kind=kind,  # type: ignore[arg-type]
            )
        )
    items.append(
        WaterfallItem(
            label="Received Power (Pr)",
            delta_db=round(received_power_dbw, 3),
            cumulative_dbw=round(received_power_dbw, 3),
            kind="total",
        )
    )
    return items


def _build_formula_steps(
    *,
    params: LinkParametersInput,
    tx_watts: float,
    tx_dbw: float,
    slant_range_km: float,
    eirp_dbw: float,
    fspl_db: float,
    total_prop_loss_db: float,
    received_power_dbw: float,
    noise_power_dbw: float,
    snr_db: float,
    k_t_dbw_hz: float,
    cn0_db_hz: float,
    eb_n0_db: float,
    link_margin_db: float,
    propagation_delay_s: float,
    propagation_delay_ms: float,
    g_over_t_db_k: float,
    status: str,
) -> list[FormulaStep]:
    return [
        FormulaStep(
            name="1. Satellite Slant Range",
            symbol="d",
            formula="d = sqrt((R + h)^2 - R^2 cos^2(E)) - R sin(E)",
            variables=[
                FormulaVariable(symbol="R", description="Mean Earth radius", value=EARTH_RADIUS_KM, unit="km"),
                FormulaVariable(symbol="h", description="Satellite orbital altitude", value=params.satellite_altitude_km, unit="km"),
                FormulaVariable(symbol="E", description="Ground elevation angle", value=params.elevation_angle_deg, unit="deg"),
            ],
            substituted=f"sqrt(({EARTH_RADIUS_KM:.1f} + {params.satellite_altitude_km:.2f})^2 - {EARTH_RADIUS_KM:.1f}^2 * cos^2({params.elevation_angle_deg:.2f}°)) - {EARTH_RADIUS_KM:.1f} * sin({params.elevation_angle_deg:.2f}°)",
            result=round(slant_range_km, 4),
            unit="km",
            interpretation=f"Line-of-sight RF path distance is {slant_range_km:.2f} km (compared to {params.satellite_altitude_km:.1f} km nadir altitude).",
        ),
        FormulaStep(
            name="2. Transmitter Power Conversion",
            symbol="P_tx(dBW)",
            formula="P(dBW) = 10 log10(P_watts)",
            variables=[
                FormulaVariable(symbol="P_watts", description="Linear transmitter power", value=round(tx_watts, 4), unit="W"),
            ],
            substituted=f"10 * log10({tx_watts:.4f})",
            result=round(tx_dbw, 4),
            unit="dBW",
            interpretation=f"{tx_watts:.2f} W corresponds to {tx_dbw:.2f} dBW ({tx_dbw + 30:.2f} dBm).",
        ),
        FormulaStep(
            name="3. Effective Isotropic Radiated Power",
            symbol="EIRP",
            formula="EIRP = P_tx + G_tx - L_tx",
            variables=[
                FormulaVariable(symbol="P_tx", description="Transmitter power", value=round(tx_dbw, 3), unit="dBW"),
                FormulaVariable(symbol="G_tx", description="Transmitter antenna gain", value=params.tx_antenna_gain_dbi, unit="dBi"),
                FormulaVariable(symbol="L_tx", description="Tx cable/feeder loss", value=params.tx_feeder_loss_db, unit="dB"),
            ],
            substituted=f"{tx_dbw:.3f} + {params.tx_antenna_gain_dbi:.2f} - {params.tx_feeder_loss_db:.2f}",
            result=round(eirp_dbw, 4),
            unit="dBW",
            interpretation=f"Effective power radiated toward the main beam direction is {eirp_dbw:.2f} dBW.",
        ),
        FormulaStep(
            name="4. Free Space Path Loss (ITU-R P.525)",
            symbol="FSPL",
            formula="FSPL = 92.45 + 20 log10(f_GHz) + 20 log10(d_km)",
            variables=[
                FormulaVariable(symbol="f_GHz", description="Carrier frequency", value=params.frequency_ghz, unit="GHz"),
                FormulaVariable(symbol="d_km", description="Slant range", value=round(slant_range_km, 3), unit="km"),
            ],
            substituted=f"92.45 + 20*log10({params.frequency_ghz:.4f}) + 20*log10({slant_range_km:.3f})",
            result=round(fspl_db, 4),
            unit="dB",
            interpretation=f"Geometric spreading attenuation across {slant_range_km:.1f} km at {params.frequency_ghz:.3f} GHz is {fspl_db:.2f} dB.",
        ),
        FormulaStep(
            name="5. Total Propagation Loss",
            symbol="L_prop",
            formula="L_prop = FSPL + L_atm + L_rain + L_pol + L_shadow",
            variables=[
                FormulaVariable(symbol="FSPL", description="Free space path loss", value=round(fspl_db, 3), unit="dB"),
                FormulaVariable(symbol="L_atm", description="Atmospheric gas loss", value=params.atmospheric_attenuation_db, unit="dB"),
                FormulaVariable(symbol="L_rain", description="Rain attenuation", value=params.rain_attenuation_db, unit="dB"),
                FormulaVariable(symbol="L_pol", description="Polarization mismatch loss", value=params.polarization_loss_db, unit="dB"),
                FormulaVariable(symbol="L_shadow", description="Obstruction / canopy shadowing", value=params.obstruction_loss_db, unit="dB"),
            ],
            substituted=f"{fspl_db:.3f} + {params.atmospheric_attenuation_db:.2f} + {params.rain_attenuation_db:.2f} + {params.polarization_loss_db:.2f} + {params.obstruction_loss_db:.2f}",
            result=round(total_prop_loss_db, 4),
            unit="dB",
            interpretation=f"Combined channel loss including {total_prop_loss_db - fspl_db:.2f} dB of environmental/obstruction impairments.",
        ),
        FormulaStep(
            name="6. Received Signal Power",
            symbol="P_r",
            formula="P_r = EIRP + G_rx - L_prop - L_rx",
            variables=[
                FormulaVariable(symbol="EIRP", description="Effective isotropic radiated power", value=round(eirp_dbw, 3), unit="dBW"),
                FormulaVariable(symbol="G_rx", description="Receiver antenna gain", value=params.rx_antenna_gain_dbi, unit="dBi"),
                FormulaVariable(symbol="L_prop", description="Total propagation loss", value=round(total_prop_loss_db, 3), unit="dB"),
                FormulaVariable(symbol="L_rx", description="Rx cable/feeder loss", value=params.rx_feeder_loss_db, unit="dB"),
            ],
            substituted=f"{eirp_dbw:.3f} + {params.rx_antenna_gain_dbi:.2f} - {total_prop_loss_db:.3f} - {params.rx_feeder_loss_db:.2f}",
            result=round(received_power_dbw, 4),
            unit="dBW",
            interpretation=f"Arriving signal is {received_power_dbw:.2f} dBW ({received_power_dbw + 30:.2f} dBm), which is {received_power_dbw - params.receiver_sensitivity_dbw:+.2f} dB vs receiver sensitivity.",
        ),
        FormulaStep(
            name="7. Thermal Noise Power",
            symbol="N",
            formula="N = 10 log10(k * T * B)",
            variables=[
                FormulaVariable(symbol="k", description="Boltzmann constant", value=BOLTZMANN_K_J_K, unit="J/K"),
                FormulaVariable(symbol="T", description="System noise temperature", value=params.system_noise_temp_k, unit="K"),
                FormulaVariable(symbol="B", description="Receiver bandwidth", value=params.bandwidth_hz, unit="Hz"),
            ],
            substituted=f"10 * log10({BOLTZMANN_K_J_K:.6e} * {params.system_noise_temp_k:.1f} * {params.bandwidth_hz:.1f})",
            result=round(noise_power_dbw, 4),
            unit="dBW",
            interpretation=f"Integrated thermal noise floor across {params.bandwidth_hz/1000:.2f} kHz is {noise_power_dbw:.2f} dBW.",
        ),
        FormulaStep(
            name="8. Signal-to-Noise Ratio",
            symbol="SNR",
            formula="SNR = P_r - N",
            variables=[
                FormulaVariable(symbol="P_r", description="Received signal power", value=round(received_power_dbw, 3), unit="dBW"),
                FormulaVariable(symbol="N", description="Thermal noise power", value=round(noise_power_dbw, 3), unit="dBW"),
            ],
            substituted=f"{received_power_dbw:.3f} - ({noise_power_dbw:.3f})",
            result=round(snr_db, 4),
            unit="dB",
            interpretation=f"Pre-detection carrier-to-noise power ratio in channel bandwidth B is {snr_db:.2f} dB.",
        ),
        FormulaStep(
            name="9. Carrier-to-Noise Density Ratio",
            symbol="C/N0",
            formula="C/N0 = P_r - 10 log10(k * T)",
            variables=[
                FormulaVariable(symbol="P_r", description="Received signal power", value=round(received_power_dbw, 3), unit="dBW"),
                FormulaVariable(symbol="N0", description="Noise spectral density 10 log10(kT)", value=round(k_t_dbw_hz, 3), unit="dBW/Hz"),
            ],
            substituted=f"{received_power_dbw:.3f} - ({k_t_dbw_hz:.3f})",
            result=round(cn0_db_hz, 4),
            unit="dB-Hz",
            interpretation=f"Bandwidth-independent signal quality metric is {cn0_db_hz:.2f} dB-Hz.",
        ),
        FormulaStep(
            name="10. Energy Per Bit to Noise Density Ratio",
            symbol="Eb/N0",
            formula="Eb/N0 = C/N0 - 10 log10(R_b)",
            variables=[
                FormulaVariable(symbol="C/N0", description="Carrier-to-noise density ratio", value=round(cn0_db_hz, 3), unit="dB-Hz"),
                FormulaVariable(symbol="R_b", description="Bit data rate", value=params.data_rate_bps, unit="bps"),
            ],
            substituted=f"{cn0_db_hz:.3f} - 10*log10({params.data_rate_bps:.1f})",
            result=round(eb_n0_db, 4),
            unit="dB",
            interpretation=f"Achieved bit energy per noise density at {params.data_rate_bps:.0f} bps is {eb_n0_db:.2f} dB.",
        ),
        FormulaStep(
            name="11. Link Margin",
            symbol="Margin",
            formula="Link Margin = (Eb/N0)_avail - (Eb/N0)_req",
            variables=[
                FormulaVariable(symbol="(Eb/N0)_avail", description="Available Eb/N0", value=round(eb_n0_db, 3), unit="dB"),
                FormulaVariable(symbol="(Eb/N0)_req", description="Required Eb/N0 threshold", value=params.required_eb_n0_db, unit="dB"),
            ],
            substituted=f"{eb_n0_db:.3f} - {params.required_eb_n0_db:.2f}",
            result=round(link_margin_db, 4),
            unit="dB",
            interpretation=f"Link status is {status} with {link_margin_db:+.2f} dB excess margin above demodulation threshold.",
        ),
        FormulaStep(
            name="12. One-Way Propagation Delay",
            symbol="tau",
            formula="Delay = (d_km * 1000) / c",
            variables=[
                FormulaVariable(symbol="d_km", description="Slant range", value=round(slant_range_km, 3), unit="km"),
                FormulaVariable(symbol="c", description="Speed of light", value=SPEED_OF_LIGHT_M_S, unit="m/s"),
            ],
            substituted=f"({slant_range_km:.3f} * 1000) / {SPEED_OF_LIGHT_M_S:.0f}",
            result=round(propagation_delay_ms, 4),
            unit="ms",
            interpretation=f"Free-space radio wave transit time is {propagation_delay_ms:.2f} ms ({propagation_delay_s:.5f} s).",
        ),
        FormulaStep(
            name="13. Receiver Figure of Merit",
            symbol="G/T",
            formula="G/T = G_rx - 10 log10(T)",
            variables=[
                FormulaVariable(symbol="G_rx", description="Receiver antenna gain", value=params.rx_antenna_gain_dbi, unit="dBi"),
                FormulaVariable(symbol="T", description="System noise temperature", value=params.system_noise_temp_k, unit="K"),
            ],
            substituted=f"{params.rx_antenna_gain_dbi:.2f} - 10*log10({params.system_noise_temp_k:.1f})",
            result=round(g_over_t_db_k, 4),
            unit="dB/K",
            interpretation=f"Receiver sensitivity figure of merit at antenna reference plane is {g_over_t_db_k:.2f} dB/K.",
        ),
    ]


def generate_recommendations(
    uplink: LinkCalculationResult,
    downlink: LinkCalculationResult,
    req: MultiHopLinkBudgetRequest,
) -> list[str]:
    """Generate physics-derived engineering recommendations when any hop is marginal or failed."""
    recs: list[str] = []
    worst_margin = min(uplink.link_margin_db, downlink.link_margin_db)
    limiting = "Uplink" if uplink.link_margin_db <= downlink.link_margin_db else "Downlink"
    limiting_params = req.uplink if limiting == "Uplink" else req.downlink
    limiting_res = uplink if limiting == "Uplink" else downlink

    if worst_margin < 3.0 or not (uplink.operational and downlink.operational):
        deficit = max(0.0, 3.0 - worst_margin)
        if not limiting_res.operational and any("Elevation" in r for r in limiting_res.failure_reasons):
            recs.append(
                f"{limiting} elevation ({limiting_params.elevation_angle_deg:.1f}°) is below minimum ({limiting_params.min_elevation_angle_deg:.1f}°): wait for a higher pass or hand over to a satellite with higher elevation."
            )
        if not limiting_res.operational and any("not geometrically visible" in r for r in limiting_res.failure_reasons):
            recs.append(
                "Terminal is outside satellite geometric horizon: select another visible satellite or wait for orbital pass."
            )
        if deficit > 0:
            needed_watts = limiting_res.tx_power_watts * (10.0 ** (deficit / 10.0))
            recs.append(
                f"{limiting} margin is {limiting_res.link_margin_db:.2f} dB (needs +{deficit:.2f} dB to reach Good 3 dB): increase Tx power from {limiting_res.tx_power_watts:.2f} W toward {min(needed_watts, 20.0):.2f} W within handset/payload limits, or improve antenna gain by {deficit:.1f} dBi."
            )
            reduced_rate = limiting_params.data_rate_bps / (10.0 ** (deficit / 10.0))
            recs.append(
                f"Alternatively, reduce {limiting.lower()} data rate from {limiting_params.data_rate_bps:.0f} bps to <= {max(300, int(reduced_rate))} bps to recover {deficit:.2f} dB of Eb/N0."
            )
        if limiting_params.obstruction_loss_db > 2.0:
            recs.append(
                f"Obstruction/shadowing loss is {limiting_params.obstruction_loss_db:.1f} dB: move subscriber to an open clearing away from canopy/structures to recover up to {limiting_params.obstruction_loss_db - 1.0:.1f} dB."
            )
        if req.gateway_feeder_downlink and not req.gateway_feeder_downlink.operational:
            recs.append(
                "Primary ground gateway feeder link failed: route traffic through an alternate operational ground gateway."
            )
    else:
        recs.append(
            f"All evaluated hops meet operational link budget criteria (minimum margin {worst_margin:.2f} dB). Link can sustain emergency voice/SOS traffic."
        )
    return recs


def evaluate_multihop_link_budget(req: MultiHopLinkBudgetRequest) -> MultiHopLinkBudgetResponse:
    """Evaluate uplink, downlink, and optional satellite-gateway feeder hops."""
    uplink_res = compute_link_budget(req.uplink)
    downlink_res = compute_link_budget(req.downlink)
    gw_down_res = compute_link_budget(req.gateway_feeder_downlink) if req.gateway_feeder_downlink else None
    gw_up_res = compute_link_budget(req.gateway_feeder_uplink) if req.gateway_feeder_uplink else None

    hops = [uplink_res, downlink_res]
    if gw_down_res:
        hops.append(gw_down_res)
    if gw_up_res:
        hops.append(gw_up_res)

    end_to_end_margin = min(h.link_margin_db for h in hops)
    # One-way user -> sat -> gateway delay (or user -> sat -> user if no gateway supplied)
    if gw_down_res:
        end_to_end_delay_ms = uplink_res.propagation_delay_ms + gw_down_res.propagation_delay_ms
    else:
        end_to_end_delay_ms = uplink_res.propagation_delay_ms + downlink_res.propagation_delay_ms

    if not all(h.operational for h in hops):
        overall_status = "Failed"
    elif end_to_end_margin >= req.uplink.margin_excellent_db:
        overall_status = "Excellent"
    elif end_to_end_margin >= req.uplink.margin_good_db:
        overall_status = "Good"
    else:
        overall_status = "Marginal"

    recs = generate_recommendations(uplink_res, downlink_res, req)
    return MultiHopLinkBudgetResponse(
        uplink=uplink_res,
        downlink=downlink_res,
        gateway_feeder_downlink=gw_down_res,
        gateway_feeder_uplink=gw_up_res,
        end_to_end_margin_db=round(end_to_end_margin, 4),
        end_to_end_delay_ms=round(end_to_end_delay_ms, 4),
        overall_status=overall_status,
        regenerative_payload=req.regenerative_payload,
        recommendations=recs,
    )


def compute_parameter_sweep(req: SweepRequest) -> list[dict]:
    """Sweep one input parameter over [start, stop] while holding all others constant."""
    values = np.linspace(req.start, req.stop, req.steps)
    rows: list[dict] = []
    for val in values:
        updated = req.base_params.model_copy(update={req.parameter: float(val)})
        if req.parameter == "tx_power_watts":
            updated = updated.model_copy(update={"tx_power_dbw": None})
        res = compute_link_budget(updated)
        rows.append(
            {
                "x": round(float(val), 4),
                "slant_range_km": res.slant_range_km,
                "fspl_db": res.fspl_db,
                "received_power_dbw": res.received_power_dbw,
                "eb_n0_db": res.eb_n0_db,
                "link_margin_db": res.link_margin_db,
                "propagation_delay_ms": res.propagation_delay_ms,
                "status": res.status,
            }
        )
    return rows


def compare_orbits(req: OrbitComparisonRequest) -> list[dict]:
    """Compare illustrative LEO, MEO, and GEO satellite links side-by-side."""
    configs = [
        {"orbit_type": "LEO", "altitude_km": 780.0, "sat_gain_dbi": req.rx_antenna_gain_dbi, "sat_noise_k": 500.0},
        {"orbit_type": "MEO", "altitude_km": 8000.0, "sat_gain_dbi": max(req.rx_antenna_gain_dbi, 24.0), "sat_noise_k": 450.0},
        {"orbit_type": "GEO", "altitude_km": 35786.0, "sat_gain_dbi": max(req.rx_antenna_gain_dbi, 38.0), "sat_noise_k": 400.0},
    ]
    results = []
    for cfg in configs:
        # Also compute uncompensated identical-gain baseline so students see raw distance penalty!
        params_matched = LinkParametersInput(
            frequency_ghz=req.frequency_ghz,
            tx_power_watts=req.tx_power_watts,
            tx_antenna_gain_dbi=req.tx_antenna_gain_dbi,
            rx_antenna_gain_dbi=req.rx_antenna_gain_dbi,
            satellite_altitude_km=cfg["altitude_km"],
            elevation_angle_deg=req.elevation_angle_deg,
            system_noise_temp_k=500.0,
            bandwidth_hz=25000.0,
            data_rate_bps=req.data_rate_bps,
        )
        matched_res = compute_link_budget(params_matched)

        params_realistic = params_matched.model_copy(
            update={
                "rx_antenna_gain_dbi": cfg["sat_gain_dbi"],
                "system_noise_temp_k": cfg["sat_noise_k"],
            }
        )
        realistic_res = compute_link_budget(params_realistic)
        results.append(
            {
                "orbit_type": cfg["orbit_type"],
                "altitude_km": cfg["altitude_km"],
                "slant_range_km": realistic_res.slant_range_km,
                "fspl_db": realistic_res.fspl_db,
                "one_way_delay_ms": realistic_res.propagation_delay_ms,
                "round_trip_user_gw_ms": round(realistic_res.propagation_delay_ms * 2.0, 4),
                "matched_antenna_margin_db": matched_res.link_margin_db,
                "typical_payload_rx_gain_dbi": cfg["sat_gain_dbi"],
                "typical_payload_margin_db": realistic_res.link_margin_db,
                "typical_status": realistic_res.status,
            }
        )
    return results
