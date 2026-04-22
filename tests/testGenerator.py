from dataGenerator import generateRepository, generate_containers

def test_generate_repository_size():
    repo = generateRepository(num_bays=4, cells_per_bay=8, bay_cap=1200.0, forbidden_ratio=0.1, seed=42)
    assert len(repo.cells) == 32
    assert len(repo.bay_heat_caps) == 4

def test_generate_containers_size():
    containers = generate_containers(n=10, seed=42)
    assert len(containers) == 10