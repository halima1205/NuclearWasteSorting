import random
from typing import List
from modelsContainer import Container
from modelsCell import Cell
from modelsRepository import Repository

# generates a synthetic repository layout
# repository modelled as a 2D grid of cells
# cells grouped into bays (some marked unusable)
# all bays have identical thermal capacity limits
def generateRepository(
        num_bays: int,
        cells_per_bay: int,
        bay_cap: float = 6000.0,
        forbidden_ratio: float = 0.1,
        seed: int = 42  # use of a seed ensures reproducability
) -> Repository:
    random.seed(seed)

    cells = []
    cell_id = 0

    for bay in range(num_bays):
        for x in range(cells_per_bay):
            usable = random.random() > forbidden_ratio  # randomly marks few cells as unusable
            cells.append(
                Cell(
                    id = cell_id,
                    bay_id = bay,
                    x = x,
                    y = bay,  # bay index as y coordinates
                    usable = usable
                )
            )
            cell_id += 1

    bay_heat_caps = {b: bay_cap for b in range(num_bays)}  #assigns a thermal cap to each bay
    return Repository(cells = cells, bay_heat_caps = bay_heat_caps)

    # generates synthetic nuclear waste containers
    # waste types occur in fixed proportions
    # HLW produces more head on average
    # heat values sampled from uniform ranges for simplicity
def generate_containers(n: int, seed: int = 42) -> List[Container]:
    random.seed(seed)
    containers = []

    for i in range(n):
        waste_type = random.choices(
            ["HLW", "ILW", "LLW"],
            weights = [0.3, 0.4, 0.3]
        )[0]

        # heat model assumption based on waste type
        if waste_type == "HLW":
            heat = random.uniform(300, 600)
        elif waste_type == "ILW":
            heat = random.uniform(120, 350)
        else:
            heat = random.uniform(30, 150)

        containers.append(
            Container(
                id = i,
                heat_w = round(heat, 2),
                waste_type = waste_type
            )
        )
    return containers