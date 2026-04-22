from dataGenerator import generateRepository, generate_containers
from constraintsCheck import check_all_constraints
from objectivesMetrics import bay_heat_totals, max_bay_heat
from greedySolver import greedy_baseline
from gaSolver import ga_solve

try:
    from cpsatSolver import cpsat_solver
    cp_sat_available = True
except Exception:
    cpsat_solver = None
    cp_sat_available = False


def print_solution(
    title,
    repo,
    containers,
    assignment,
    heat_threshold: float = 400.0,
    d_min: float = 2.0,
) -> None:

    # prints a summary of one solver, constraint checks and bay totals
    ok, messages = check_all_constraints(
        repo, containers, assignment, heat_threshold, d_min
    )

    print(f"\n--- {title} ---")
    print("Assignment valid:", ok)
    print("Constraint check:", messages)
    print("Number of assignments generated:", len(assignment))

    print("\nAssignments (container -> cell):")
    for cont_id, cell_id in sorted(assignment.items()):
        print(f"Container {cont_id} -> Cell {cell_id}")

    print("\nBay heat totals:")
    totals = bay_heat_totals(repo, containers, assignment)
    for bay_id, total in totals.items():
        print(f"Bay {bay_id}: {total:.2f} W")

    print(f"Objective (max bay heat): {max_bay_heat(repo, containers, assignment):.2f} W")

# generates an example scenario and runs the available solvers
def main() -> None:
    heat_threshold = 400.0
    d_min = 2.0

    repo = generateRepository(
        num_bays=4,
        cells_per_bay=8,
        bay_cap=1200.0,
        forbidden_ratio=0.15,
        seed=42,
    )

    containers = generate_containers(n=10, seed=42)

    print("Number of containers generated:", len(containers))
    print("Number of repository cells:", len(repo.cells))
    print("Number of usable cells:", sum(1 for cell in repo.cells if cell.usable))
    print("CP-SAT available:", cp_sat_available)

    # Greedy
    try:
        greedy_assignment = greedy_baseline(
            repo,
            containers,
            heat_threshold=heat_threshold,
            d_min=d_min,
        )
        print_solution(
            "Greedy baseline",
            repo,
            containers,
            greedy_assignment,
            heat_threshold,
            d_min,
        )
    except Exception as exc:
        print(f"\nGreedy failed: {exc}")

    # CP-SAT
    if cp_sat_available and cpsat_solver is not None:
        try:
            cpsat_assignment, cpsat_status, cpsat_obj = cpsat_solver(
                repo,
                containers,
                heat_threshold=heat_threshold,
                d_min=d_min,
                time_limit=10.0,
            )

            print(f"\nCP-SAT status: {cpsat_status}")
            print(f"CP-SAT objective from solver: {cpsat_obj:.2f} W")

            if cpsat_assignment:
                print_solution(
                    "CP-SAT Solver",
                    repo,
                    containers,
                    cpsat_assignment,
                    heat_threshold,
                    d_min,
                )
            else:
                print("No feasible CP-SAT solution found")

        except Exception as exc:
            print(f"\nCP-SAT failed: {exc}")
    else:
        print("\nCP-SAT skipped: CP-SAT is not available")

    # GA
    try:
        ga_assignment, ga_status, ga_obj = ga_solve(
            repo,
            containers,
            heat_threshold=heat_threshold,
            d_min=d_min,
            population_size=80,
            generations=150,
            crossover_rate=0.9,
            mutation_rate=0.2,
            tournament_size=3,
            seed=42,
        )

        print(f"\nGA status: {ga_status}")
        print(f"GA objective from solver: {ga_obj:.2f} W")

        if ga_assignment:
            print_solution(
                "GA Solver",
                repo,
                containers,
                ga_assignment,
                heat_threshold,
                d_min,
            )
        else:
            print("No feasible GA solution found")

    except Exception as exc:
        print(f"\nGA failed: {exc}")


if __name__ == "__main__":
    main()