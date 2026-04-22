from typing import List
from modelsRepository import Repository
from modelsContainer import Container
from constraintsCheck import(
    Assignment,
    check_unique_cells,
    check_forbidden_cells,
    check_bay_heat_caps,
    check_min_spacing
)
from objectivesMetrics import max_bay_heat

# greedy baseline
# sorts containers by heat, highest first
# for each container, chooses the most usable cell that keeps the layout feasible and gives the lowest resulting max bay heat
def greedy_baseline(
        repo: Repository,
        containers: List[Container],
        heat_threshold: float = 400.0,
        d_min: float = 2.0
) -> Assignment:
    usable_cells = [cell for cell in repo.cells if cell.usable]

    if len(usable_cells) < len(containers):
        raise ValueError("There are not enough usable cells for all containers")

    assignment: Assignment = {}
    used_cells_ids = set()

    # hottest containers first
    sorted_containers = sorted(containers, key=lambda c: c.heat_w, reverse = True)

    for container in sorted_containers:
        best_cell_id = None
        best_score = float("inf")

        for cell in usable_cells:
            if cell.id in used_cells_ids:
                continue

            trial_assignment = assignment.copy()
            trial_assignment[container.id] = cell.id

            # checks only the constraints that matter during the incremental placement
            checks = [
                check_unique_cells(trial_assignment),
                check_forbidden_cells(repo, trial_assignment),
                check_bay_heat_caps(repo, containers, trial_assignment),
                check_min_spacing(repo, containers, trial_assignment, heat_threshold, d_min),
            ]

            if not all(ok for ok, _ in checks):
                continue

            score = max_bay_heat(repo, containers, trial_assignment)
            if score < best_score:
                best_score = score
                best_cell_id = cell.id

        if best_cell_id is None:
            raise ValueError(
            f"No suitable cell found for container {container.id}. "
            f"Try increasing repository size or loosening constraints."
            )

        assignment[container.id] = best_cell_id
        used_cells_ids.add(best_cell_id)

    return assignment




