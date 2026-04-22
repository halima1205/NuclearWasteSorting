import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from constraintsCheck import check_all_constraints
from dataGenerator import generateRepository, generate_containers
from gaSolver import ga_solve
from greedySolver import greedy_baseline
from objectivesMetrics import bay_heat_totals, max_bay_heat
from visual import plot_bay_heat_totals, plot_repo_heatmap
try:
    from cpsatSolver import cpsat_solver
    CP_SAT_AVAILABLE = True
except Exception:
    cpsat_solver = None
    CP_SAT_AVAILABLE = False

# simple gui that lets user generate instance, run solvers and inspect plots
class RepositoryGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Repository Layout Optimisation")
        self.geometry("1250x760")

        self.repo = None
        self.containers = None
        self.assignment = {}
        self.current_algorithm = None
        self.current_figure_canvas = None

        self._build_layout()
        self.generate_instance()

    # builds the gui buttons, inputs and plotting area
    def _build_layout(self) -> None:
        control_frame = ttk.Frame(self, padding=12)
        control_frame.pack(side=tk.LEFT, fill=tk.Y)

        plot_frame = ttk.Frame(self, padding=12)
        plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.plot_host = ttk.Frame(plot_frame)
        self.plot_host.pack(fill=tk.BOTH, expand=True)

        self.summary = tk.Text(control_frame, width=44, height=18)
        self.summary.grid(column=0, row=12, columnspan=2, pady=(12, 0))

        self.inputs = {}
        field_specs = [
            ("Bays", "4"),
            ("Cells per bay", "8"),
            ("Bay cap", "1600"),
            ("Forbidden ratio", "0.10"),
            ("Containers", "10"),
            ("Heat threshold", "400"),
            ("Min spacing", "2.0"),
            ("Seed", "42"),
        ]

        for row_index, (label, default) in enumerate(field_specs):
            ttk.Label(control_frame, text=label).grid(column=0, row=row_index, sticky="w", pady=3)
            entry = ttk.Entry(control_frame)
            entry.insert(0, default)
            entry.grid(column=1, row=row_index, sticky="ew", pady=3)
            self.inputs[label] = entry

        ttk.Label(control_frame, text="Algorithm").grid(column=0, row=8, sticky="w", pady=3)
        choices = ["Greedy", "GA"] + (["CP-SAT"] if CP_SAT_AVAILABLE else [])
        self.algorithm_var = tk.StringVar(value=choices[0])
        combo = ttk.Combobox(control_frame, textvariable=self.algorithm_var, values=choices, state="readonly")
        combo.grid(column=1, row=8, sticky="ew", pady=3)

        ttk.Button(control_frame, text="Generate instance", command=self.generate_instance).grid(
            column=0, row=9, sticky="ew", pady=(10, 3)
        )
        ttk.Button(control_frame, text="Run selected", command=self.run_selected_algorithm).grid(
            column=1, row=9, sticky="ew", pady=(10, 3)
        )
        ttk.Button(control_frame, text="Run all", command=self.run_all_algorithms).grid(
            column=0, row=10, sticky="ew", pady=3
        )
        ttk.Button(control_frame, text="Save charts", command=self.save_current_charts).grid(
            column=1, row=10, sticky="ew", pady=3
        )
        ttk.Button(control_frame, text="Show bay totals", command=self.show_bay_totals).grid(
            column=0, row=11, sticky="ew", pady=3
        )
        ttk.Button(control_frame, text="Show heat map", command=self.show_heatmap).grid(
            column=1, row=11, sticky="ew", pady=3
        )

    # reads and converts all user input gui parameters into a numerical value
    def _read_inputs(self) -> dict:
        return {
            "num_bays": int(self.inputs["Bays"].get()),
            "cells_per_bay": int(self.inputs["Cells per bay"].get()),
            "bay_cap": float(self.inputs["Bay cap"].get()),
            "forbidden_ratio": float(self.inputs["Forbidden ratio"].get()),
            "n_containers": int(self.inputs["Containers"].get()),
            "heat_threshold": float(self.inputs["Heat threshold"].get()),
            "d_min": float(self.inputs["Min spacing"].get()),
            "seed": int(self.inputs["Seed"].get()),
        }

    # generates a new synthetic repository instance from the gui input fields
    def generate_instance(self) -> None:
        params = self._read_inputs()
        self.repo = generateRepository(
            num_bays=params["num_bays"],
            cells_per_bay=params["cells_per_bay"],
            bay_cap=params["bay_cap"],
            forbidden_ratio=params["forbidden_ratio"],
            seed=params["seed"],
        )
        self.containers = generate_containers(params["n_containers"], seed=params["seed"])
        self.assignment = {}
        self.current_algorithm = None
        self.summary.delete("1.0", tk.END)
        self.summary.insert(
            tk.END,
            (
                f"Generated instance\n"
                f"Bays: {params['num_bays']}\n"
                f"Cells per bay: {params['cells_per_bay']}\n"
                f"Usable cells: {sum(1 for cell in self.repo.cells if cell.usable)}\n"
                f"Containers: {len(self.containers)}\n"
            ),
        )
        self.show_empty_layout()

    # displays the generated repo before any containers are assigned
    def show_empty_layout(self) -> None:
        empty_assignment = {}
        figure = plot_repo_heatmap(
            self.repo,
            self.containers,
            empty_assignment,
            title="Generated repository layout",
        )
        self._render_figure(figure)

    # replaces the current displayed matplotlib fig inside the gui
    def _render_figure(self, figure) -> None:
        if self.current_figure_canvas is not None:
            self.current_figure_canvas.get_tk_widget().destroy()
        self.current_figure_canvas = FigureCanvasTkAgg(figure, master=self.plot_host)
        self.current_figure_canvas.draw()
        self.current_figure_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # executes the selected solver and shows its summary and visuals
    def run_selected_algorithm(self) -> None:
        params = self._read_inputs()
        algorithm = self.algorithm_var.get()

        try:
            if algorithm == "Greedy":
                assignment = greedy_baseline(
                    self.repo,
                    self.containers,
                    params["heat_threshold"],
                    params["d_min"],
                )
                status = "FEASIBLE"
                objective = max_bay_heat(self.repo, self.containers, assignment)

            elif algorithm == "GA":
                assignment, status, objective = ga_solve(
                    self.repo,
                    self.containers,
                    heat_threshold=params["heat_threshold"],
                    d_min=params["d_min"],
                    seed=params["seed"],
                )

            else:
                assignment, status, objective = cpsat_solver(
                    self.repo,
                    self.containers,
                    heat_threshold=params["heat_threshold"],
                    d_min=params["d_min"],
                    time_limit=10.0,
                )

        except Exception as exc:
            messagebox.showerror("Run failed", str(exc))
            return

        self.assignment = assignment
        self.current_algorithm = algorithm

        ok, messages = check_all_constraints(
            self.repo,
            self.containers,
            assignment,
            params["heat_threshold"],
            params["d_min"],
        )

        totals = bay_heat_totals(self.repo, self.containers, assignment) if assignment else {}

        totals_text = "\n".join(
            f"  Bay {bay_id}: {total:.2f} W" for bay_id, total in totals.items()
        ) if totals else "  No bay totals available"

        messages_text = "\n".join(str(msg) for msg in messages) if messages else "None"

        self.summary.delete("1.0", tk.END)
        self.summary.insert(
            tk.END,
            (
                f"Algorithm: {algorithm}\n"
                f"Status: {status}\n"
                f"Constraint valid: {ok}\n"
                f"Objective (max bay heat): {objective:.2f} W\n\n"
                f"Bay totals:\n{totals_text}\n\n"
                f"Messages:\n{messages_text}\n"
            ),
        )

        self.show_heatmap()

    # runs every available solver in sequence and displays their summaries
    def run_all_algorithms(self) -> None:
        outputs = []
        for algorithm in ["Greedy", "GA"] + (["CP-SAT"] if CP_SAT_AVAILABLE else []):
            self.algorithm_var.set(algorithm)
            self.run_selected_algorithm()
            outputs.append(self.summary.get("1.0", tk.END).strip())

        self.summary.delete("1.0", tk.END)
        self.summary.insert(tk.END, "\n\n".join(outputs))

    # plots the current assignment as a heat map
    def show_heatmap(self) -> None:
        if self.repo is None or self.containers is None:
            return
        figure = plot_repo_heatmap(
            self.repo,
            self.containers,
            self.assignment,
            title=(self.current_algorithm or "Repository") + " solver heat map",
        )
        self._render_figure(figure)

    # plots the total assigned heat per bay for the current assignment
    def show_bay_totals(self) -> None:
        if self.repo is None or self.containers is None:
            return
        figure = plot_bay_heat_totals(
            self.repo,
            self.containers,
            self.assignment,
            title=(self.current_algorithm or "Repository") + " bay heat totals",
        )
        self._render_figure(figure)

    # saves the current heat map and bay total plots to the outputs file/directory
    def save_current_charts(self) -> None:
        if self.repo is None or self.containers is None:
            messagebox.showwarning("Nothing to save", "Generate or run an instance first.")
            return

        try:
            output_dir = Path(__file__).resolve().parent / "outputs" / "gui_exports"
            output_dir.mkdir(parents=True, exist_ok=True)

            params = self._read_inputs()

            algorithm_name = (self.current_algorithm or "instance").lower().replace(" ", "_")
            scenario_tag = (
                f"b{params['num_bays']}_"
                f"cpb{params['cells_per_bay']}_"
                f"n{params['n_containers']}_"
                f"f{str(params['forbidden_ratio']).replace('.', '_')}_"
                f"s{params['seed']}"
            )

            heatmap_path = output_dir / f"{algorithm_name}_{scenario_tag}_heatmap.png"
            totals_path = output_dir / f"{algorithm_name}_{scenario_tag}_bay_totals.png"

            plot_repo_heatmap(
                self.repo,
                self.containers,
                self.assignment,
                title=(self.current_algorithm or "Repository") + " solver heat map",
                save_path=str(heatmap_path),
            )

            plot_bay_heat_totals(
                self.repo,
                self.containers,
                self.assignment,
                title=(self.current_algorithm or "Repository") + " bay heat totals",
                save_path=str(totals_path),
            )

            messagebox.showinfo(
                "Saved",
                f"Charts saved to:\n{output_dir}\n\n{heatmap_path.name}\n{totals_path.name}",
            )

        except Exception as exc:
            messagebox.showerror("Save failed", str(exc))




def launch_gui() -> None:
    app = RepositoryGUI()
    app.mainloop()

if __name__ == "__main__":
    launch_gui()

