from typing import Dict, List
from modelsRepository import Repository
from modelsContainer import Container
from constraintsCheck import (
    Assignment, check_all_containers_assigned, check_unique_cells,
    check_forbidden_cells, check_bay_heat_caps, check_min_spacing)

# returns total heat per bay
def bay_heat_totals(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment
) -> Dict[int, float]:

    heat_by_container = {c.id: c.heat_w for c in containers}
    cell_to_bay = {cell.id: cell.bay_id for cell in repo.cells}
    totals: Dict[int, float] = {bay_id: 0.0 for bay_id in repo.bay_heat_caps.keys()}

    for cont_id, cell_id in assignment.items():
        bay_id = cell_to_bay[cell_id]
        totals[bay_id] += heat_by_container[cont_id]
    return totals

# returns the max total heat in any bay
def max_bay_heat(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment
) -> float:
    totals = bay_heat_totals(repo, containers, assignment)
    return max(totals.values()) if totals else 0.0

def count_constraint_violations(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
        heat_threshold: float = 400.0,
        d_min: float = 2.0
) -> int:
    checks = [
        check_all_containers_assigned(containers, assignment),
        check_unique_cells(assignment),
        check_forbidden_cells(repo, assignment),
        check_bay_heat_caps(repo, containers, assignment),
        check_min_spacing(repo, containers, assignment, heat_threshold, d_min),
    ]
    return sum(1 for ok, _ in checks if not ok)
