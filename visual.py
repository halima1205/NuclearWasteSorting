from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from constraintsCheck import Assignment
from modelsContainer import Container
from modelsRepository import Repository
from objectivesMetrics import bay_heat_totals

def heatByCell(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
):
    # build a map from each cell id to the heat of the container currently present
    heat_by_container = {c.id: c.heat_w for c in containers}
    values = {}

    for container_id, cell_id in assignment.items():
        values[cell_id] = heat_by_container[container_id]

    for cell in repo.cells:
        values.setdefault(cell.id, 0.0)

    return values

def plot_repo_heatmap(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
        title: str = "Repository Heat Distribution",
        save_path: Optional[str] = None,
):
    # creates a heat map scatter plot showing repository cells and their heat values
    heat_by_cell = heatByCell(repo, containers, assignment)

    fig, ax = plt.subplots(figsize=(10, 5))
    usable_x = []
    usable_y = []
    usable_heat = []
    forbidden_x = []
    forbidden_y = []

    for cell in repo.cells:
        if cell.usable:
            usable_x.append(cell.x)
            usable_y.append(cell.y)
            usable_heat.append(heat_by_cell[cell.id])
        else:
            forbidden_x.append(cell.x)
            forbidden_y.append(cell.y)

    scatter = ax.scatter(usable_x, usable_y, c=usable_heat, s=700, marker="s")
    if forbidden_x:
        ax.scatter(forbidden_x, forbidden_y, s=700, marker="x")

    for cell in repo.cells:
        ax.text(cell.x, cell.y, str(cell.id), ha="center", va="center", fontsize=8)

    fig.colorbar(scatter, ax=ax, label="Assigned container heat (W)")
    ax.set_title(title)
    ax.set_xlabel("Cell position within bay")
    ax.set_ylabel("Bay")

    y_values = sorted({cell.y for cell in repo.cells})
    ax.set_yticks(y_values)
    ax.set_yticklabels(y_values)

    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)

    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight", dpi=200)

    return fig

def plot_bay_heat_totals(
        repo: Repository,
        containers: List[Container],
        assignment: Assignment,
        title: str = "Bay Heat Totals by Repository Bay",
        save_path: Optional[str] = None,
):
    # creates a car cart of the total assigned heat in each bay
    totals = bay_heat_totals(repo, containers, assignment)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bay_ids = list(sorted(totals.keys()))
    values = [totals[bay_id] for bay_id in bay_ids]
    caps = [repo.bay_heat_caps[bay_id] for bay_id in bay_ids]

    ax.bar(bay_ids, values)
    ax.plot(bay_ids, caps, linestyle="--", marker="o")
    ax.set_title(title)
    ax.set_xlabel("Bay")
    ax.set_ylabel("Total Assigned Heat (W)")
    ax.set_xticks(bay_ids)
    ax.grid(True, axis="y", alpha=0.3)

    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight", dpi=200)

    return fig

def plot_algorithms_comparison(
        results_rows: List[Dict[str, object]],
        metric: str,
        title: str,
        save_path: Optional[str] = None,
):
    # creates a bar chart comparing the average value of metric across the algorithms
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped: Dict[str, List[float]] = {}
    for row in results_rows:
        grouped.setdefault(str(row["algorithm"]), []).append(float(row[metric]))

    labels = sorted(grouped.keys())
    values = [sum(grouped[label]) / len(grouped) for label in labels]

    ax.bar(labels, values)
    ax.set_title(title)
    ax.set_ylabel(metric.replace ("_", " ").title())
    ax.grid(True,axis = "y", alpha = 0.3)

    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight", dpi=200)

    return fig

