from dataclasses import dataclass
from typing import List, Dict
from modelsCell import Cell

# represents the underground repository structure
# includes thermal capacity limits per bay (Θ_b)
@dataclass(frozen=True)
class Repository:
    cells: List[Cell] # all the cells in the repository
    bay_heat_caps: Dict[int, float] # bay_id > thermal limit (Θ_b)