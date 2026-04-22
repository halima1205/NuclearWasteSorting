from pathlib import Path
from benchmark import run_benchmarks

def test_benchmark_runs_and_writes_outputs(tmp_path):
    rows = run_benchmarks(
        output_dir=str(tmp_path),
        scenarios=[(4, 8, 1200.0, 0.10, 10)],
        seeds=[42],
    )

    assert len(rows) > 0
    assert (tmp_path / "benchmark_results.csv").exists()
    assert (tmp_path / "avg_runtime.png").exists()
    assert (tmp_path / "avg_objective.png").exists()