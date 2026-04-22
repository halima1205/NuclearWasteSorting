import csv
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional

from constraintsCheck import check_all_constraints
from dataGenerator import generateRepository, generate_containers
from gaSolver import ga_solve
from greedySolver import greedy_baseline
from objectivesMetrics import count_constraint_violations, max_bay_heat
from visual import plot_algorithms_comparison

try:
    from cpsatSolver import cpsat_solver
    CP_SAT_AVAILABLE = True
except Exception:
    cpsat_solver = None
    CP_SAT_AVAILABLE = False


Scenario = Tuple[int, int, float, float, int]
# (num_bays, cells_per_bay, bay_cap, forbidden_ratio, n_containers)


def _run_one(
    algorithm: str,
    num_bays: int,
    cells_per_bay: int,
    bay_cap: float,
    forbidden_ratio: float,
    n_containers: int,
    seed: int,
    heat_threshold: float = 400.0,
    d_min: float = 2.0,
) -> Dict[str, object]:
    # generates one synthetic scenario, runs the requested  algorithms and returns a standardised result row
    repo = generateRepository(
        num_bays=num_bays,
        cells_per_bay=cells_per_bay,
        bay_cap=bay_cap,
        forbidden_ratio=forbidden_ratio,
        seed=seed,
    )
    containers = generate_containers(n=n_containers, seed=seed)

    start = time.perf_counter()

    try:
        if algorithm == "Greedy":
            assignment = greedy_baseline(repo, containers, heat_threshold, d_min)
            status = "FEASIBLE"
            objective = max_bay_heat(repo, containers, assignment)

        elif algorithm == "GA":
            assignment, status, objective = ga_solve(
                repo,
                containers,
                heat_threshold=heat_threshold,
                d_min=d_min,
                seed=seed,
            )

        elif algorithm == "CP-SAT":
            if not CP_SAT_AVAILABLE or cpsat_solver is None:
                return {
                    "algorithm": algorithm,
                    "num_bays": num_bays,
                    "cells_per_bay": cells_per_bay,
                    "n_containers": n_containers,
                    "seed": seed,
                    "status": "SKIPPED_NO_ORTOOLS",
                    "runtime_seconds": 0.0,
                    "objective": float("inf"),
                    "feasible": False,
                    "constraint_violations": 999,
                }

            assignment, status, objective = cpsat_solver(
                repo,
                containers,
                heat_threshold=heat_threshold,
                d_min=d_min,
                time_limit=10.0,
            )

        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")

        runtime = time.perf_counter() - start

        if not assignment:
            return {
                "algorithm": algorithm,
                "num_bays": num_bays,
                "cells_per_bay": cells_per_bay,
                "n_containers": n_containers,
                "seed": seed,
                "status": status,
                "runtime_seconds": runtime,
                "objective": float("inf"),
                "feasible": False,
                "constraint_violations": 999,
            }

        feasible, _ = check_all_constraints(
            repo, containers, assignment, heat_threshold, d_min
        )

        return {
            "algorithm": algorithm,
            "num_bays": num_bays,
            "cells_per_bay": cells_per_bay,
            "n_containers": n_containers,
            "seed": seed,
            "status": status,
            "runtime_seconds": runtime,
            "objective": objective,
            "feasible": feasible,
            "constraint_violations": count_constraint_violations(
                repo,
                containers,
                assignment,
                heat_threshold,
                d_min,
            ),
        }

    except Exception as exc:
        runtime = time.perf_counter() - start
        return {
            "algorithm": algorithm,
            "num_bays": num_bays,
            "cells_per_bay": cells_per_bay,
            "n_containers": n_containers,
            "seed": seed,
            "status": f"ERROR: {exc}",
            "runtime_seconds": runtime,
            "objective": float("inf"),
            "feasible": False,
            "constraint_violations": 999,
        }

# runs all configured algorithms across all scenarios and seeds then saves summary artefacts
def run_benchmarks(
    output_dir: str = "outputs",
    scenarios: Optional[List[Scenario]] = None,
    seeds: Optional[List[int]] = None,
) -> List[Dict[str, object]]:
    if scenarios is None:
        scenarios = [
            (4, 8, 1600.0, 0.10, 10),
            (5, 10, 2200.0, 0.10, 16),
            (6, 12, 2800.0, 0.12, 24),
        ]

    if seeds is None:
        seeds = [11, 22, 33]

    algorithms = ["Greedy", "GA"]
    if CP_SAT_AVAILABLE:
        algorithms.append("CP-SAT")

    rows: List[Dict[str, object]] = []

    for num_bays, cells_per_bay, bay_cap, forbidden_ratio, n_containers in scenarios:
        for seed in seeds:
            for algorithm in algorithms:
                row = _run_one(
                    algorithm=algorithm,
                    num_bays=num_bays,
                    cells_per_bay=cells_per_bay,
                    bay_cap=bay_cap,
                    forbidden_ratio=forbidden_ratio,
                    n_containers=n_containers,
                    seed=seed,
                )
                rows.append(row)
                print(
                    f"[{algorithm}] bays={num_bays}, cells_per_bay={cells_per_bay}, "
                    f"containers={n_containers}, seed={seed} -> {row['status']}"
                )

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    csv_path = output_path / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    valid_rows = [
        row for row in rows
        if isinstance(row["objective"], (int, float)) and row["objective"] != float("inf")
    ]

    if valid_rows:
        plot_algorithms_comparison(
            valid_rows,
            metric="runtime_seconds",
            title="Average runtime by algorithm",
            save_path=str(output_path / "avg_runtime.png"),
        )
        plot_algorithms_comparison(
            valid_rows,
            metric="objective",
            title="Average max bay heat by algorithm",
            save_path=str(output_path / "avg_objective.png"),
        )

    return rows


if __name__ == "__main__":
    results = run_benchmarks()
    print("\nFinished benchmarking.")
    print("CP-SAT available:", CP_SAT_AVAILABLE)
    print("Rows written:", len(results))