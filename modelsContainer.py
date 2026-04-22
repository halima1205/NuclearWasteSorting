from dataclasses import dataclass

# will represent a cask for nuclear waste
# container i ∈ C in model
@dataclass(frozen=True) # ensures immutability
class Container:
    id: int
    heat_w:  float # watts
    waste_type:  str # HLW / ILW / LLW
