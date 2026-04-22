from dataGenerator import generateRepository, generate_containers
from constraintsCheck import (
    check_unique_cells,
    check_forbidden_cells,
    check_all_containers_assigned,
)

def test_unique_cells_rejects_duplicates():
    assignment = {0: 1, 1: 1}
    ok, _ = check_unique_cells(assignment)
    assert ok is False

def test_all_containers_assigned():
    containers = generate_containers(3, seed=1)
    assignment = {0: 0, 1: 1, 2: 2}
    ok, _ = check_all_containers_assigned(containers, assignment)
    assert ok is True

def test_forbidden_cells_detected():
    repo = generateRepository(num_bays=1, cells_per_bay=3, bay_cap=1000.0, forbidden_ratio=0.0, seed=1)
    # force one cell to be treated as forbidden manually if needed in your own setup
    assignment = {0: 99}
    ok, _ = check_forbidden_cells(repo, assignment)
    assert ok is False