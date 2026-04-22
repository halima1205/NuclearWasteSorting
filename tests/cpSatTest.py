from dataGenerator import generateRepository, generate_containers
from constraintsCheck import check_all_constraints

try:
    from cpsatSolver import cpsat_solver
    CP_SAT_AVAILABLE = True
except Exception:
    cpsat_solver = None
    CP_SAT_AVAILABLE = False


def test_cpsat_returns_feasible_solution():
    if not CP_SAT_AVAILABLE:
        return

    repo = generateRepository(num_bays=4, cells_per_bay=8, bay_cap=1200.0, forbidden_ratio=0.1, seed=42)
    containers = generate_containers(n=10, seed=42)

    assignment, status, _ = cpsat_solver(
        repo,
        containers,
        heat_threshold=400.0,
        d_min=2.0,
        time_limit=10.0,
    )

    assert status in ["FEASIBLE", "OPTIMAL"]
    ok, _ = check_all_constraints(repo, containers, assignment, heat_threshold=400.0, d_min=2.0)
    assert ok is True