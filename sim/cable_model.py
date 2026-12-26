"""
Scaled 2 km (20 x 100 m) 3-Phase + Return Underground Cable Bench Simulator.

Simulates:
- Healthy, Open Circuit, Line-to-Ground (L-G), Line-to-Line (L-L), Short Circuit
- Varying fault resistance Rf (0 Ohm to 100 kOhm), including intermittent faults
- Component tolerances (0.1% R, 1% C), temperature drift, and ADC/current noise
"""

from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np


FAULT_TYPES = ("healthy", "open_circuit", "line_to_ground", "line_to_line", "short_circuit")


@dataclass
class CableConfig:
    total_length_m: float = 2000.0
    segment_length_m: float = 100.0
    r_per_100m_ohm: float = 1.00
    c_per_100m_nf: float = 10.0
    r_tol: float = 0.001          # 0.1%
    c_tol: float = 0.01           # 1.0%
    alpha_t: float = 5e-5         # Metal film TCR (/degC)
    t0_c: float = 25.0
    i_test_a: float = 0.010       # 10 mA constant current
    c_stray_nf: float = 0.12      # 120 pF stray board capacitance
    v_compliance_v: float = 4.5   # 5V bench rail compliance limit


@dataclass
class FaultScenario:
    fault_type: str
    distance_m: float             # 0 to 2000 m (ignored if healthy)
    fault_resistance_ohm: float = 0.0
    intermittent: bool = False
    temp_c: float = 25.0
    healthy_conductor_available: bool = True


class CableSimulator:
    def __init__(self, config: Optional[CableConfig] = None, seed: int = 42):
        self.cfg = config or CableConfig()
        self.rng = np.random.default_rng(seed)

    def _effective_r_per_m(self, temp_c: float) -> float:
        r_nom = self.cfg.r_per_100m_ohm / self.cfg.segment_length_m
        r_tol_factor = self.rng.normal(1.0, self.cfg.r_tol / 3.0)
        temp_factor = 1.0 + self.cfg.alpha_t * (temp_c - self.cfg.t0_c)
        return r_nom * r_tol_factor * temp_factor

    def _effective_c_per_m_nf(self) -> float:
        c_nom = self.cfg.c_per_100m_nf / self.cfg.segment_length_m
        return c_nom * self.rng.normal(1.0, self.cfg.c_tol / 3.0)

    def simulate_measurement(self, scenario: FaultScenario, n_burst: int = 32) -> Dict[str, float]:
        if scenario.fault_type not in FAULT_TYPES:
            raise ValueError(f"Unknown fault_type: {scenario.fault_type}")

        L = self.cfg.total_length_m
        x = float(np.clip(scenario.distance_m, 0.0, L))
        rf = max(0.0, float(scenario.fault_resistance_ohm))
        r_m = self._effective_r_per_m(scenario.temp_c)
        c_m = self._effective_c_per_m_nf()
        i_test = self.cfg.i_test_a * self.rng.normal(1.0, 0.002 / 3.0)
        v_comp = self.cfg.v_compliance_v

        # Nominal healthy values
        c_healthy = c_m * L + self.cfg.c_stray_nf
        v_l1_n = v_comp
        v_l2_n = v_comp
        v_l3_n = v_comp
        v_l1_l2 = v_comp
        alpha_murray = np.nan
        c_l1 = c_healthy
        c_l2 = c_healthy
        c_l3 = c_healthy

        if scenario.fault_type == "healthy":
            v_l1_n = v_comp
            v_l2_n = v_comp
            v_l3_n = v_comp
            v_l1_l2 = v_comp

        elif scenario.fault_type == "open_circuit":
            # L1 is open at x; DC current cannot flow -> compliance voltage
            v_l1_n = v_comp
            c_l1 = c_m * x + self.cfg.c_stray_nf

        elif scenario.fault_type == "line_to_ground":
            # L1 to Return (N/G) fault at x with Rf
            v_raw = i_test * (2.0 * r_m * x + rf)
            v_l1_n = min(v_comp, v_raw)
            if scenario.healthy_conductor_available and rf < 50000.0:
                # Murray loop ratio alpha = x / (2L)
                # High Rf reduces bridge sensitivity -> more noise
                bridge_noise = self.rng.normal(0.0, 1e-4 + 1e-7 * rf)
                alpha_murray = float(np.clip(x / (2.0 * L) + bridge_noise, 0.0, 1.0))

        elif scenario.fault_type == "line_to_line":
            # L1 to L2 fault at x with Rf
            v_raw = i_test * (2.0 * r_m * x + rf)
            v_l1_l2 = min(v_comp, v_raw)
            v_l1_n = v_comp
            if scenario.healthy_conductor_available and rf < 50000.0:
                bridge_noise = self.rng.normal(0.0, 1e-4 + 1e-7 * rf)
                alpha_murray = float(np.clip(x / (2.0 * L) + bridge_noise, 0.0, 1.0))

        elif scenario.fault_type == "short_circuit":
            # Dead/low-R short across L1-L2-L3 (no healthy conductor)
            v_raw = i_test * (2.0 * r_m * x + rf)
            v_l1_n = min(v_comp, v_raw)
            v_l2_n = min(v_comp, v_raw)
            v_l1_l2 = min(v_comp, v_raw)
            alpha_murray = np.nan  # No healthy conductor available

        # Simulate burst sampling for noise + intermittent transients
        v_burst = self.rng.normal(v_l1_n, 2e-5, size=n_burst)
        if scenario.intermittent and scenario.fault_type != "healthy":
            # Randomly drop/spike 20-40% of samples to simulate intermittent arc/open
            n_drop = int(self.rng.integers(max(1, n_burst // 5), max(2, n_burst // 2)))
            idx = self.rng.choice(n_burst, size=n_drop, replace=False)
            v_burst[idx] = v_comp if scenario.fault_type != "open_circuit" else v_comp * 0.5

        v_l1_n_meas = float(np.median(v_burst))
        v_burst_std = float(np.std(v_burst))
        v_burst_ptp = float(np.ptp(v_burst))

        return {
            "v_l1_n": v_l1_n_meas + float(self.rng.normal(0.0, 1.5e-5)),
            "v_l2_n": float(v_l2_n + self.rng.normal(0.0, 1.5e-5)),
            "v_l3_n": float(v_l3_n + self.rng.normal(0.0, 1.5e-5)),
            "v_l1_l2": float(v_l1_l2 + self.rng.normal(0.0, 1.5e-5)),
            "i_test_a": float(i_test),
            "alpha_murray": float(alpha_murray) if not np.isnan(alpha_murray) else np.nan,
            "c_l1_nf": float(c_l1 + self.rng.normal(0.0, 0.05)),
            "c_l2_nf": float(c_l2 + self.rng.normal(0.0, 0.05)),
            "c_l3_nf": float(c_l3 + self.rng.normal(0.0, 0.05)),
            "c_healthy_nf": float(c_healthy),
            "temp_c": float(scenario.temp_c + self.rng.normal(0.0, 0.1)),
            "v_burst_std": v_burst_std,
            "v_burst_ptp": v_burst_ptp,
            "healthy_conductor_available": float(scenario.healthy_conductor_available),
        }
