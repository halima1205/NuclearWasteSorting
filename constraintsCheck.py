from typing import Dict, List, Tuple
import math
from modelsRepository import Repository
from modelsContainer import Container

# assignment representation
# container_id -> cell_id
Assignment = Dict[int, int]

def check_all_containers_assigned(
        containers: List[Container],
        assignment: Assignment,
) -> Tuple[bool, str]:

    # constraint 1: every cask must be assigned exactly once
    required_ids = {c.id for c in containers}
    assigned_ids = set(assignment.keys())

    missing = required_ids - assigned_ids
    extra = assigned_ids - required_ids

    if missing:
        return False, f"Missing containers: {sorted(missing)}"
    if extra:
        return False, f"Unknown container IDs in assignment: {sorted(extra)}"
    return True, "OK"

#constraint 2: at most one cask per cell
def check_unique_cells(assignment: Assignment) -> Tuple[bool, str]:
    used_cells = list(assignment.values())
    if len(set(used_cells)) != len(used_cells):
        return False, f"multiple containers assigned to the same cell"
    return True, "OK"


# constraint 5: containers cannot be placed in forbidden/unusable cells
def check_forbidden_cells(
        repo: Repository,
        assignment: Assignment,
) -> Tuple[bool, str]:

    usable_cells = {cell.id for cell in repo.cells if cell.usable}
    invalid = [cid for cid in assignment.values() if cid not in usable_cells]

    if invalid:
        return False, f"forbidden cells used: {sorted(set(invalid))}"
    return True, "OK"

# constraint 3: total heat per bay must not exceed its thermal capacity
def check_bay_heat_caps(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
) -> Tuple[bool, str]:

    heat_by_container = {c.id: c.heat_w for c in containers}
    cell_to_bay = {cell.id: cell.bay_id for cell in repo.cells}

    bay_heat = {}

    # accumulate heat per bay
    for cont_id, cell_id in assignment.items():
        if cell_id not in cell_to_bay:
            return False, f"Cell {cell_id} does not exist in this reposiotry"

        bay = cell_to_bay[cell_id]
        bay_heat[bay] = bay_heat.get(bay, 0.0) + heat_by_container[cont_id]

    # checks against bay thermal limits
    violations = []
    for bay, total_heat in bay_heat.items():
        if total_heat > repo.bay_heat_caps[bay]:
            violations.append(
                f"Bay {bay}: {total_heat:.1f} > {repo.bay_heat_caps[bay]:.1f}"
            )

    if violations:
        return False, "; ".join(violations)
    return True, "OK"

# computes Euclidean distance between two cells
# used for minimum spacing constraints
def distance(cell_a, cell_b) -> float:
    return math.hypot(cell_a.x - cell_b.x, cell_a.y - cell_b.y)


# constraint 4: high heat containers CANNOT be placed too close together
def check_min_spacing(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
        heat_threshold: float = 400.0,
        d_min: float = 2.0
) -> Tuple[bool, str]:

    cell_map = {cell.id: cell for cell in repo.cells}
    heat_map = {c.id: c.heat_w for c in containers}

# get all assigned high-heat containers
    high_heat = [
        cid for cid in assignment.keys()
        if heat_map[cid] >= heat_threshold
    ]

    for i in range(len(high_heat)):
        for j in range(i + 1, len(high_heat)):
            ci, cj = high_heat[i], high_heat[j]
            cell_i = cell_map[assignment[ci]]
            cell_j = cell_map[assignment[cj]]

            if distance(cell_i, cell_j) < d_min:
                return False, (f"Spacing violation between containers {ci} and {cj}")

    return True, "ok"

# checks all the constraints at once
def check_all_constraints(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
        heat_threshold: float = 400.0,
        d_min: float = 2.0
) -> Tuple[bool, List [str]]:

    results = [
        check_all_containers_assigned(containers, assignment),
        check_unique_cells(assignment),
        check_forbidden_cells(repo, assignment),
        check_bay_heat_caps(repo, containers, assignment),
        check_min_spacing(repo, containers, assignment, heat_threshold, d_min),
    ]
    errors = [message for ok, message in results if not ok]
    if errors:
        return False, errors
    return True, ["Ok"]