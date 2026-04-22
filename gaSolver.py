import random
from typing import Dict, List, Tuple

from modelsRepository import Repository
from modelsContainer import Container
from constraintsCheck import Assignment, check_all_constraints
from objectivesMetrics import max_bay_heat

# solves the repository layout problem using GA
# returns assignment, status (feasible / not feasible) and objective value
def ga_solve(
    repo: Repository,
    containers: List[Container],
    heat_threshold: float = 400.0,
    d_min: float = 2.0,
    population_size: int = 80,
    generations: int = 150,
    crossover_rate: float = 0.9,
    mutation_rate: float = 0.2,
    tournament_size: int = 3,
    seed: int = 42
) -> Tuple[Assignment, str, float]:


    rng = random.Random(seed)


    # Fixed container order: each chromosome position corresponds to one container in this order
    ordered_containers = sorted(containers, key=lambda c: c.id)
    container_ids = [c.id for c in ordered_containers]

    usable_cells = [cell.id for cell in repo.cells if cell.usable]

    if len(usable_cells) < len(containers):
        raise ValueError("Not enough usable cells for all containers")

    cell_map = {cell.id: cell for cell in repo.cells}
    heat_map = {c.id: c.heat_w for c in containers}
    cell_to_bay = {cell.id: cell.bay_id for cell in repo.cells}

    # Decode chromosome -> assignment
    # chromosome = list of unique cell_ids, one per container position
    def decode(chromosome: List[int]) -> Assignment:
        return {container_ids[i]: chromosome[i] for i in range(len(container_ids))}


    # Count spacing violations for high-heat containers
    def count_spacing_violations(assignment: Assignment) -> int:
        high_heat_ids = [cid for cid in assignment.keys() if heat_map[cid] >= heat_threshold]
        violations = 0

        for i in range(len(high_heat_ids)):
            for j in range(i + 1, len(high_heat_ids)):
                ci = high_heat_ids[i]
                cj = high_heat_ids[j]

                cell_i = cell_map[assignment[ci]]
                cell_j = cell_map[assignment[cj]]

                dx = cell_i.x - cell_j.x
                dy = cell_i.y - cell_j.y
                distance = (dx * dx + dy * dy) ** 0.5

                if distance < d_min:
                    violations += 1

        return violations


    # Compute thermal-capacity penalty
    def bay_overrun_penalty(assignment: Assignment) -> float:
        bay_totals = {bay_id: 0.0 for bay_id in repo.bay_heat_caps.keys()}

        for cont_id, cell_id in assignment.items():
            bay_id = cell_to_bay[cell_id]
            bay_totals[bay_id] += heat_map[cont_id]

        penalty = 0.0
        for bay_id, total in bay_totals.items():
            cap = repo.bay_heat_caps[bay_id]
            if total > cap:
                penalty += (total - cap)

        return penalty

    # Fitness:
    # lower is better
    # objective = max bay heat
    # add large penalties for violations

    def fitness(chromosome: List[int]) -> float:
        assignment = decode(chromosome)

        objective = max_bay_heat(repo, containers, assignment)
        overrun = bay_overrun_penalty(assignment)
        spacing_violations = count_spacing_violations(assignment)

        # Strong penalty terms so feasible solutions are preferred
        penalty = (10000.0 * overrun) + (100000.0 * spacing_violations)
        return objective + penalty


    # Create a random individual: choose unique usable cells for all containers
    def random_individual() -> List[int]:
        return rng.sample(usable_cells, len(container_ids))


    # Tournament selection
    def tournament_select(population: List[List[int]]) -> List[int]:
        competitors = rng.sample(population, tournament_size)
        competitors.sort(key=fitness)
        return competitors[0][:]


    # Repairing crossover: build child from parents while preserving unique cell assignments
    def crossover(parent1: List[int], parent2: List[int]) -> Tuple[List[int], List[int]]:
        if rng.random() > crossover_rate:
            return parent1[:], parent2[:]

        def make_child(p1: List[int], p2: List[int]) -> List[int]:
            child = [None] * len(p1)
            used = set()

            # First pass: randomly inherit gene from either parent where possible
            for idx in range(len(p1)):
                chosen = p1[idx] if rng.random() < 0.5 else p2[idx]
                if chosen not in used:
                    child[idx] = chosen
                    used.add(chosen)

            # Second pass: fill remaining positions from parents
            fallback_pool = p1 + p2 + usable_cells
            for idx in range(len(child)):
                if child[idx] is None:
                    for gene in fallback_pool:
                        if gene not in used:
                            child[idx] = gene
                            used.add(gene)
                            break

            return child

        return make_child(parent1, parent2), make_child(parent2, parent1)

    # Mutation: either swap two positions or replace one gene with an unused cell
    def mutate(chromosome: List[int]) -> List[int]:
        child = chromosome[:]

        if rng.random() < mutation_rate:
            # Swap mutation
            i, j = rng.sample(range(len(child)), 2)
            child[i], child[j] = child[j], child[i]

        if rng.random() < mutation_rate:
            # Replacement mutation with unused cell
            used = set(child)
            unused = [c for c in usable_cells if c not in used]
            if unused:
                idx = rng.randrange(len(child))
                child[idx] = rng.choice(unused)

        return child

    # Initial population
    population = [random_individual() for _ in range(population_size)]

    best_overall = min(population, key=fitness)
    best_feasible = None
    best_feasible_obj = float("inf")

    # Track any feasible solution in initial population
    for indiv in population:
        assignment = decode(indiv)
        ok, _ = check_all_constraints(repo, containers, assignment, heat_threshold, d_min)
        if ok:
            obj = max_bay_heat(repo, containers, assignment)
            if obj < best_feasible_obj:
                best_feasible = indiv[:]
                best_feasible_obj = obj

    # Evolution loop
    for _ in range(generations):
        new_population: List[List[int]] = []

        # Elitism: carry forward the best current individual
        elite = min(population, key=fitness)
        new_population.append(elite[:])

        while len(new_population) < population_size:
            parent1 = tournament_select(population)
            parent2 = tournament_select(population)

            child1, child2 = crossover(parent1, parent2)
            child1 = mutate(child1)
            child2 = mutate(child2)

            new_population.append(child1)
            if len(new_population) < population_size:
                new_population.append(child2)

        population = new_population

        current_best = min(population, key=fitness)
        if fitness(current_best) < fitness(best_overall):
            best_overall = current_best[:]

        # Update best feasible solution found so far
        for indiv in population:
            assignment = decode(indiv)
            ok, _ = check_all_constraints(repo, containers, assignment, heat_threshold, d_min)
            if ok:
                obj = max_bay_heat(repo, containers, assignment)
                if obj < best_feasible_obj:
                    best_feasible = indiv[:]
                    best_feasible_obj = obj

    # Return best feasible if one exists
    if best_feasible is not None:
        best_assignment = decode(best_feasible)
        return best_assignment, "FEASIBLE", best_feasible_obj

    # If no feasible solution was found, return best overall penalised attempt
    best_assignment = decode(best_overall)
    return best_assignment, "NO_FEASIBLE", fitness(best_overall)