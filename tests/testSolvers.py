from dataGenerator import generateRepository, generate_containers
from greedySolver import greedy_baseline
from gaSolver import ga_solve
from constraintsCheck import check_all_constraints

def test_greedy_returns_feasible_solution():
    repo = generateRepository(num_bays=4, cells_per_bay=8, bay_cap=1200.0, forbidden_ratio=0.1, seed=42)
    containers = generate_containers(n=10, seed=42)
    assignment = greedy_baseline(repo, containers, heat_threshold=400.0, d_min=2.0)
    ok, _ = check_all_constraints(repo, containers, assignment, heat_threshold=400.0, d_min=2.0)
    assert ok is True

def test_ga_returns_assignment():
    repo = generateRepository(num_bays=4, cells_per_bay=8, bay_cap=1200.0, forbidden_ratio=0.1, seed=42)
    containers = generate_containers(n=10, seed=42)
    assignment, status, _ = ga_solve(repo, containers, heat_threshold=400.0, d_min=2.0, seed=42)
    assert status in ["FEASIBLE", "NO_FEASIBLE"]
    assert isinstance(assignment, dict)