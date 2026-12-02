"""Unit-conversion parity and regression tests for pyrothermel.

Verifies metric vs. US-standard parity across all 53 standard fuel models
(13 Anderson + 40 Scott & Burgan), custom metric FuelModel round-trips,
SurfaceAreaToVolumeUnits / HeatPerUnitAreaUnits conversions, and
UnitsPreset.metric() docstring/code consistency.

Guards against regressions such as:
- firelab/behave#73: setCustomFuelModel ignoring KilojoulesPerKilogram
- firelab/behave#74: inverted SurfaceAreaToVolumeUnits conversion factors
"""

import math
import pytest

from pyrothermel import (
    FuelModel,
    MoistureScenario,
    PyrothermelRun,
    UnitsPreset,
    behave_core,
    units,
)

# All 53 standard burnable fuel model IDs in Behave:
# Anderson (1982) 1-13 + Scott & Burgan (2005) 40 standard models.
ANDERSON_13_IDS = list(range(1, 14))
SCOTT_BURGAN_40_IDS = (
    list(range(101, 110))   # GR1-GR9
    + list(range(121, 125)) # GS1-GS4
    + list(range(141, 150)) # SH1-SH9
    + list(range(161, 166)) # TU1-TU5
    + list(range(181, 190)) # TL1-TL9
    + list(range(201, 205)) # SB1-SB4
)
ALL_STANDARD_FUEL_IDS = ANDERSON_13_IDS + SCOTT_BURGAN_40_IDS

# Conversion factors between US-standard and metric presets.
# Thermal factors use Behave's internal mean-BTU definitions (within 0.1% of NIST IT BTU).
MPH_TO_KMH = 1.609344
CHAINS_PER_HR_TO_KM_PER_HR = 0.0201168
FT_TO_M = 0.3048
BTU_PER_FT_S_TO_KW_PER_M = 3.464140419
BTU_PER_SQFT_S_TO_KW_PER_SQM = 0.189422 * 60.0
BTU_PER_SQFT_TO_KJ_PER_SQM = 11.3653


@pytest.mark.parametrize("slope_pct", [0.0, 30.0])
def test_metric_vs_us_standard_parity_all_53_standard_fuel_models(slope_pct: float):
    """Metric and US-standard PyrothermelRun outputs must agree across all 53 models.

    Regressions like firelab/behave#73 (ignoring KilojoulesPerKilogram in
    FuelModels::setCustomFuelModel) cause ~2.33x discrepancies between the
    metric and us_standard presets on every fuel model.
    """
    assert len(ALL_STANDARD_FUEL_IDS) == 53

    moisture = MoistureScenario.from_existing(2, 2)  # D2L2
    wind_mph = 5.0
    wind_kmh = wind_mph * MPH_TO_KMH
    slope_deg = math.degrees(math.atan(slope_pct / 100.0))

    for fm_id in ALL_STANDARD_FUEL_IDS:
        fm_us = FuelModel.from_existing(fm_id, units_preset="us_standard")
        fm_si = FuelModel.from_existing(fm_id, units_preset="metric")
        assert fm_us.code == fm_si.code

        run_us = PyrothermelRun(
            fm_us,
            moisture,
            wind_mph,
            units_preset="us_standard",
            wind_input_mode="direct_midflame",
            wind_direction=180.0,
            slope=slope_deg,
            aspect=180.0,
        )
        run_si = PyrothermelRun(
            fm_si,
            moisture,
            wind_kmh,
            units_preset="metric",
            wind_input_mode="direct_midflame",
            wind_direction=180.0,
            slope=slope_deg,
            aspect=180.0,
        )

        res_us = run_us.run_surface_fire_in_direction_of_max_spread()
        res_si = run_si.run_surface_fire_in_direction_of_max_spread()

        code = fm_us.code
        assert res_si["spread_rate"] == pytest.approx(
            res_us["spread_rate"] * CHAINS_PER_HR_TO_KM_PER_HR, rel=1e-4
        ), f"{code} (slope={slope_pct}%): spread_rate mismatch"

        assert res_si["reaction_intensity"] == pytest.approx(
            res_us["reaction_intensity"] * BTU_PER_SQFT_S_TO_KW_PER_SQM, rel=5e-4
        ), f"{code} (slope={slope_pct}%): reaction_intensity mismatch"

        assert res_si["flame_length"] == pytest.approx(
            res_us["flame_length"] * FT_TO_M, rel=1e-4
        ), f"{code} (slope={slope_pct}%): flame_length mismatch"

        assert res_si["fireline_intensity"] == pytest.approx(
            res_us["fireline_intensity"] * BTU_PER_FT_S_TO_KW_PER_M, rel=5e-4
        ), f"{code} (slope={slope_pct}%): fireline_intensity mismatch"

        assert res_si["midflame_windspeed"] == pytest.approx(
            res_us["midflame_windspeed"] * MPH_TO_KMH, rel=1e-5
        ), f"{code} (slope={slope_pct}%): midflame_windspeed mismatch"

        assert res_si["direction"] == pytest.approx(
            res_us["direction"], abs=1e-4
        ), f"{code} (slope={slope_pct}%): direction mismatch"


def test_custom_metric_fuel_model_heat_and_savr_roundtrip():
    """Passing physical metric heat (kJ/kg) and SAVR (cm^-1) must convert cleanly into Behave.

    Guards against both firelab/behave#73 (heat_of_combustion stored un-converted)
    and firelab/behave#74 (SAVR multiplied instead of divided by 30.48).
    """
    # Physical SI parameters matching GR2 (102):
    # 8000 BTU/lb = 18608 kJ/kg (IT BTU) -> ~7994-8000 BTU/lb in Behave's conversion;
    # 2000 ft^-1 = 65.6168 cm^-1; 1800 ft^-1 = 59.0551 cm^-1; 1500 ft^-1 = 49.2126 cm^-1.
    custom_gr2 = FuelModel(
        units_preset="metric",
        fuel_model_number=255,
        code="CUSTOM_GR2",
        name="Custom metric GR2 parity check",
        fuel_bed_depth=0.3048,
        moisture_of_extinction_dead=0.15,
        heat_of_combustion_dead=18608.0,
        heat_of_combustion_live=18608.0,
        fuel_load_one_hour=0.0224170231,
        fuel_load_ten_hour=0.0,
        fuel_load_hundred_hour=0.0,
        fuel_load_live_herbaceous=0.224170231,
        fuel_load_live_woody=0.0,
        savr_one_hour=65.6167979,
        savr_live_herbaceous=59.0551181,
        savr_live_woody=49.2125984,
        is_dynamic=True,
    )

    moisture = MoistureScenario.from_existing(2, 2)
    run_custom = PyrothermelRun(
        custom_gr2,
        moisture,
        5.0 * MPH_TO_KMH,
        units_preset="metric",
        wind_input_mode="direct_midflame",
        wind_direction=180.0,
    )

    # Verify stored internal Behave US base units at slot 255
    stored_heat_dead = run_custom._fuel_models.getHeatOfCombustionDead(
        255, units.HeatOfCombustionUnits.BtusPerPound
    )
    stored_heat_live = run_custom._fuel_models.getHeatOfCombustionLive(
        255, units.HeatOfCombustionUnits.BtusPerPound
    )
    stored_savr_1h = run_custom._fuel_models.getSavrOneHour(
        255, units.SurfaceAreaToVolumeUnits.SquareFeetOverCubicFeet
    )
    stored_savr_lh = run_custom._fuel_models.getSavrLiveHerbaceous(
        255, units.SurfaceAreaToVolumeUnits.SquareFeetOverCubicFeet
    )
    stored_savr_lw = run_custom._fuel_models.getSavrLiveWoody(
        255, units.SurfaceAreaToVolumeUnits.SquareFeetOverCubicFeet
    )

    assert stored_heat_dead == pytest.approx(8000.0, rel=1e-3)
    assert stored_heat_live == pytest.approx(8000.0, rel=1e-3)
    assert stored_savr_1h == pytest.approx(2000.0, rel=1e-4)
    assert stored_savr_lh == pytest.approx(1800.0, rel=1e-4)
    assert stored_savr_lw == pytest.approx(1500.0, rel=1e-4)

    # Verify surface fire output agrees with standard GR2 in US units
    res_custom = run_custom.run_surface_fire_in_direction_of_max_spread()
    run_std_us = PyrothermelRun(
        FuelModel.from_existing("GR2", units_preset="us_standard"),
        moisture,
        5.0,
        units_preset="us_standard",
        wind_input_mode="direct_midflame",
        wind_direction=180.0,
    )
    res_std_us = run_std_us.run_surface_fire_in_direction_of_max_spread()

    assert res_custom["spread_rate"] == pytest.approx(
        res_std_us["spread_rate"] * CHAINS_PER_HR_TO_KM_PER_HR, rel=2e-3
    )
    assert res_custom["reaction_intensity"] == pytest.approx(
        res_std_us["reaction_intensity"] * BTU_PER_SQFT_S_TO_KW_PER_SQM, rel=2e-3
    )
    assert res_custom["flame_length"] == pytest.approx(
        res_std_us["flame_length"] * FT_TO_M, rel=2e-3
    )
    assert res_custom["fireline_intensity"] == pytest.approx(
        res_std_us["fireline_intensity"] * BTU_PER_FT_S_TO_KW_PER_M, rel=2e-3
    )


def test_savr_unit_conversions_and_heat_per_unit_area_roundtrip():
    """Verify SAVR unit conversions divide by length factors (1/L) and round-trip cleanly."""
    savr = units.SurfaceAreaToVolumeUnits
    base_ft_inv = 2000.0

    # fromBaseUnits (ft^-1 -> target) must divide by (30.48, 0.3048, 12.0)
    expected = [
        (savr.SquareFeetOverCubicFeet, base_ft_inv),
        (savr.SquareCentimetersOverCubicCentimeters, base_ft_inv / 30.48),
        (savr.SquareMetersOverCubicMeters, base_ft_inv / 0.3048),
        (savr.SquareInchesOverCubicInches, base_ft_inv / 12.0),
    ]
    for unit_enum, exp_val in expected:
        converted = savr.fromBaseUnits(base_ft_inv, unit_enum)
        assert converted == pytest.approx(exp_val, rel=1e-6)
        roundtrip = savr.toBaseUnits(converted, unit_enum)
        assert roundtrip == pytest.approx(base_ft_inv, rel=1e-6)
        assert savr.fromBaseUnits(0.0, unit_enum) == 0.0
        assert savr.toBaseUnits(0.0, unit_enum) == 0.0

    # Direct FuelModels SAVR getter parity on GR2 (102: 2000 ft^-1)
    fms = behave_core.FuelModels()
    assert fms.getSavrOneHour(102, savr.SquareCentimetersOverCubicCentimeters) == pytest.approx(
        2000.0 / 30.48, rel=1e-5
    )
    assert fms.getSavrOneHour(102, savr.SquareMetersOverCubicMeters) == pytest.approx(
        2000.0 / 0.3048, rel=1e-5
    )
    assert fms.getSavrOneHour(102, savr.SquareInchesOverCubicInches) == pytest.approx(
        2000.0 / 12.0, rel=1e-5
    )

    # HeatPerUnitAreaUnits conversion parity (1 BTU/ft^2 ≈ 11.3653 kJ/m^2 in Behave)
    hpua = units.HeatPerUnitAreaUnits
    hpua_kj_m2 = hpua.fromBaseUnits(100.0, hpua.KilojoulesPerSquareMeter)
    assert hpua_kj_m2 == pytest.approx(100.0 * BTU_PER_SQFT_TO_KJ_PER_SQM, rel=1e-5)
    assert hpua.toBaseUnits(hpua_kj_m2, hpua.KilojoulesPerSquareMeter) == pytest.approx(
        100.0, rel=1e-6
    )


def test_units_preset_metric_docstring_matches_implementation():
    """UnitsPreset.metric() and FuelModel.__init__() docstrings must match cm^2/cm^3 default."""
    metric = UnitsPreset.metric()
    assert metric.savr_units == units.SurfaceAreaToVolumeUnits.SquareCentimetersOverCubicCentimeters

    metric_doc = UnitsPreset.metric.__doc__ or ""
    assert "SquareCentimetersOverCubicCentimeters" in metric_doc
    assert "SquareMetersOverCubicMeters" not in metric_doc

    fm_doc = FuelModel.__init__.__doc__ or ""
    assert "cm^2/cm^3" in fm_doc
    assert "m^2/m^3" not in fm_doc


def test_crown_fire_getters_restored_after_behave_sync():
    """Crown transition/active ratios and fire type strings must remain bound and functional."""
    fm = FuelModel.from_existing("TU5", units_preset="metric")
    moisture = MoistureScenario.from_existing(1, 2)
    run = PyrothermelRun(
        fm,
        moisture,
        wind_speed=25.0,
        units_preset="metric",
        wind_input_mode="ten_meter",
        wind_direction=180.0,
        canopy_base_height=2.0,
        canopy_bulk_density=0.2,
        canopy_cover=0.6,
        canopy_height=20.0,
        canopy_ratio=0.5,
    )
    run.run_surface_fire_in_direction_of_max_spread()
    crown_res = run.run_crown_fire_scott_and_reinhardt()
    assert crown_res["fire_type"] in {
        "surface",
        "torching",
        "crowning",
        "conditional_crown_fire",
    }
    assert crown_res["transition_ratio"] >= 0.0
    assert crown_res["active_ratio"] >= 0.0
    assert crown_res["spread_rate"] > 0.0
