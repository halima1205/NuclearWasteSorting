from typing import Dict, List, Tuple
from ortools.sat.python import cp_model

from modelsRepository import Repository
from modelsContainer import Container
from constraintsCheck import Assignment

# solves problem using CP-SAT Solver from Google OR-Tools
def cpsat_solver(
        repo: Repository,
        containers: List[Container],
        heat_threshold: float = 400.0,
        d_min: float = 2.0,
        time_limit: float = 10.0
) -> Tuple[Assignment, str, float]:

    #C P-SAT needs integer coefficients
    # scale all heat values * 100
    model = cp_model.CpModel()
    scale = 100

    heat_by_container = {
        c.id: int(round(c.heat_w * scale)) for c in containers
    }

    bay_caps = {
        bay_id: int(round(cap * scale)) for bay_id, cap in repo.bay_heat_caps.items()
    }

    container_ids = [c.id for c in containers]
    cells = repo.cells
    cell_ids = [cell.id for cell in cells]
    usable_cell_ids = {cell.id for cell in cells if cell.usable}
    cell_to_bay = {cell.id: cell.bay_id for cell in cells}
    cell_map = {cell.id: cell for cell in cells}

    # decision variables: x[i,s] = 1 if container i is in cell s, else = 0
    x: Dict[Tuple[int, int], cp_model.IntVar] = {}
    for i in container_ids:
        for s in cell_ids:
            x[(i, s)] = model.NewBoolVar(f"x_{i}_{s}")

    # constraint 1: every container must be assigned to exactly one cell
    for i in container_ids:
        model.Add(sum(x[(i, s)] for s in cell_ids) == 1)

    # constraint 2: each cell can contain at most one container
    for s in cell_ids:
        model.Add(sum(x[(i, s)] for i in container_ids) <= 1)

    # constraint 5: forbidden / unusable cells cannot be used
    for i in container_ids:
        for s in cell_ids:
            if s not in usable_cell_ids:
                model.Add(x[(i, s)] == 0)

    # constraint 3: bay thermal caps must not be exceeded
    for bay_id in repo.bay_heat_caps.keys():
        bay_heat_expr = []
        for i in container_ids:
            for s in cell_ids:
                if cell_to_bay[s] == bay_id:
                    bay_heat_expr.append(heat_by_container[i] * (x[(i, s)]))
        model.Add(sum(bay_heat_expr) <= bay_caps[bay_id])

    # constraint 4: minimum spacing for high heat containers
    high_heat_container_ids = [
        c.id for c in containers if c.heat_w >= heat_threshold
    ]
    def distance(cell_a, cell_b) -> float:
        dx = cell_a.x - cell_b.x
        dy = cell_a.y - cell_b.y
        return (dx * dx + dy * dy) ** 0.5

    for idx_a in range(len(high_heat_container_ids)):
        for idx_b in range(idx_a +1, len(high_heat_container_ids)):
            i = high_heat_container_ids[idx_a]
            j = high_heat_container_ids[idx_b]

            for s in cell_ids:
                for t in cell_ids:
                    if s == t:
                        continue

                    if distance(cell_map[s], cell_map[t]) < d_min:
                        model.Add(x[(i, s)] + x[(j, t)] <= 1)

    # mission: minimise max bay heat
    # variable z >= heat in each bay
    # then minimise z
    z = model.NewIntVar(0, max(bay_caps.values()), "max_bay_heat")
    for bay_id in repo.bay_heat_caps.keys():
        bay_heat_expr = []
        for i in container_ids:
            for s in cell_ids:
                if cell_to_bay[s] == bay_id:
                    bay_heat_expr.append(heat_by_container[i] * x[(i, s)])
        model.Add(sum(bay_heat_expr) <= z)
    model.Minimize(z)

    # solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    status = solver.Solve(model)

    # extract solution
    assignment: Assignment = {}
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for i in container_ids:
            for s in cell_ids:
                if solver.Value(x[(i, s)]) == 1:
                    assignment[i] = s
                    break

        status_name = "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE"
        objective_value = solver.Value(z) / scale
        return assignment, status_name, objective_value

    return {}, "INFEASIBLE", float("inf")