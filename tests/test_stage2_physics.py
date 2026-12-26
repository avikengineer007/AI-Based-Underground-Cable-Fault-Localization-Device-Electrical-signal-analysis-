import numpy as np
import pytest
from sim.cable_model import CableSimulator, FaultScenario
from sim.physics_estimators import (
    capacitance_ratio_distance,
    estimate_fault_physics,
    four_wire_voltage_drop_distance,
    mad_outlier_rejection,
    murray_loop_distance,
    offset_calibrate,
)


def test_mad_outlier_rejection():
    samples = np.array([1.00, 1.01, 0.99, 1.00, 5.50, -3.20])
    inliers = mad_outlier_rejection(samples)
    assert len(inliers) == 4
    assert np.isclose(np.mean(inliers), 1.00, atol=0.01)


def test_offset_calibration():
    raw = np.array([0.05, 0.15, 0.25])
    cal = offset_calibrate(raw, 0.05)
    assert np.allclose(cal, [0.0, 0.10, 0.20])


def test_murray_loop_no_healthy_conductor():
    assert murray_loop_distance(0.25, 2000.0, healthy_conductor_available=False) is None
    assert np.isclose(murray_loop_distance(0.25, 2000.0, healthy_conductor_available=True), 1000.0)


def test_simulator_and_physics_lg_low_rf():
    sim = CableSimulator(seed=123)
    meas = sim.simulate_measurement(
        FaultScenario(fault_type="line_to_ground", distance_m=1200.0, fault_resistance_ohm=5.0)
    )
    ftype, dist, status = estimate_fault_physics(meas)
    assert ftype == "line_to_ground"
    assert dist is not None
    assert abs(dist - 1200.0) < 25.0


def test_simulator_and_physics_open_circuit():
    sim = CableSimulator(seed=123)
    meas = sim.simulate_measurement(
        FaultScenario(fault_type="open_circuit", distance_m=800.0)
    )
    ftype, dist, status = estimate_fault_physics(meas)
    assert ftype == "open_circuit"
    assert dist is not None
    assert abs(dist - 800.0) < 40.0


def test_unable_to_locate_high_rf_no_healthy():
    sim = CableSimulator(seed=123)
    meas = sim.simulate_measurement(
        FaultScenario(
            fault_type="short_circuit",
            distance_m=500.0,
            fault_resistance_ohm=300.0,
            healthy_conductor_available=False,
        )
    )
    ftype, dist, status = estimate_fault_physics(meas)
    assert dist is None
    assert status == "unable to locate"
