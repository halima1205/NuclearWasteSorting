from dataclasses import dataclass

@dataclass(frozen=True)
# single storage cell within the repository
# for storage location s ∈ S
class Cell:
    id: int
    bay_id: int # id for the bay that this cell belongs to
    x: int # x coordinate
    y: int # y coordinate
    usable: bool = True
