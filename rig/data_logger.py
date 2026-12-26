"""
Rig Data Logger (ESP32 Serial + Simulated-Rig Fallback).

Collects benchtop rig measurements separately from simulation training data,
labeling every row with its data source ('rig_hardware' vs 'simulated_rig').
"""

import argparse
import json
import time
from pathlib import Path
import pandas as pd
from sim.cable_model import CableSimulator, FaultScenario


def log_simulated_rig(
    out_csv: str = "data/rig_measurements.csv",
    n_samples: int = 10,
) -> pd.DataFrame:
    """Generate a labeled simulated-rig dataset for no-hardware verification."""
    sim = CableSimulator(seed=777)
    rows = []
    scenarios = [
        FaultScenario("healthy", 0.0, 0.0),
        FaultScenario("line_to_ground", 500.0, 10.0),
        FaultScenario("line_to_ground", 1500.0, 100.0),
        FaultScenario("line_to_line", 800.0, 5.0),
        FaultScenario("open_circuit", 1200.0, 0.0),
        FaultScenario("short_circuit", 400.0, 2.0, healthy_conductor_available=False),
    ]
    for sc in scenarios:
        for _ in range(n_samples):
            t0 = time.perf_counter()
            meas = sim.simulate_measurement(sc)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            meas["true_fault_type"] = sc.fault_type
            meas["true_distance_m"] = sc.distance_m
            meas["true_rf_ohm"] = sc.fault_resistance_ohm
            meas["response_time_ms"] = dt_ms
            meas["source"] = "simulated_rig"
            rows.append(meas)

    df = pd.DataFrame(rows)
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return df


def log_serial_rig(port: str, baud: int = 115200, count: int = 20, out_csv: str = "data/rig_measurements.csv"):
    """Read JSON lines from ESP32 over Serial and save to CSV."""
    import serial  # type: ignore

    rows = []
    with serial.Serial(port, baud, timeout=2.0) as ser:
        while len(rows) < count:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line.startswith("{"):
                continue
            data = json.loads(line)
            data["source"] = "rig_hardware"
            rows.append(data)

    df = pd.DataFrame(rows)
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate-rig", action="store_true")
    parser.add_argument("--port", type=str, default="COM3")
    parser.add_argument("--out", type=str, default="data/rig_measurements.csv")
    args = parser.parse_args()

    if args.simulate_rig:
        df = log_simulated_rig(args.out)
        print(f"Logged {len(df)} simulated-rig rows to {args.out}")
    else:
        df = log_serial_rig(args.port, out_csv=args.out)
        print(f"Logged {len(df)} hardware-rig rows to {args.out}")
