import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .analyzer import STLAnalyzer
from .gcode_parser import GCodeParser
from .visualizer import ModelVisualizer


class VisualizerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("3D Print Pre-flight Inspector & Toolpath Visualizer")
        self.root.geometry("640x580")
        self.root.minsize(560, 500)

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.file_path_var = tk.StringVar()
        self.wall_thickness_var = tk.DoubleVar(value=1.2)
        self.overhang_angle_var = tk.DoubleVar(value=45.0)
        self.auto_bed_var = tk.BooleanVar(value=True)

        self.current_mesh = None
        self.current_report = None
        self.gcode_parser = None
        self.gcode_stats = None
        self.is_gcode_mode = False

        self._build_ui()

    def _build_ui(self):
        file_frame = ttk.LabelFrame(self.root, text=" Target Mesh or G-code File ", padding=10)
        file_frame.pack(fill="x", padx=15, pady=8)

        file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var)
        file_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ttk.Button(file_frame, text="Browse...", command=self._browse_file)
        browse_btn.pack(side="right")

        param_frame = ttk.LabelFrame(self.root, text=" Slicing & Analysis Parameters (STL Only) ", padding=10)
        param_frame.pack(fill="x", padx=15, pady=4)

        ttk.Label(param_frame, text="Wall Thickness (mm):").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Spinbox(param_frame, from_=0.4, to=4.0, increment=0.4, textvariable=self.wall_thickness_var, width=8).grid(
            row=0, column=1, sticky="w", padx=10, pady=4
        )

        ttk.Label(param_frame, text="Overhang Threshold (°):").grid(row=0, column=2, sticky="w", pady=4)
        ttk.Spinbox(param_frame, from_=30.0, to=80.0, increment=5.0, textvariable=self.overhang_angle_var, width=8).grid(
            row=0, column=3, sticky="w", padx=10, pady=4
        )

        ttk.Checkbutton(param_frame, text="Auto-Drop & Center (Z=0)", variable=self.auto_bed_var).grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(8, 2)
        )

        btn_frame = ttk.Frame(self.root, padding=5)
        btn_frame.pack(fill="x", padx=15, pady=4)

        analyze_btn = ttk.Button(btn_frame, text="Run Analysis / Parse", command=self._run_analysis)
        analyze_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.visualize_btn = ttk.Button(btn_frame, text="Launch 3D Viewport", command=self._launch_visualizer, state="disabled")
        self.visualize_btn.pack(side="right", fill="x", expand=True, padx=(4, 0))

        report_frame = ttk.LabelFrame(self.root, text=" Analysis & Toolpath Report ", padding=10)
        report_frame.pack(fill="both", expand=True, padx=15, pady=8)

        self.result_text = tk.Text(report_frame, height=12, font=("Courier New", 9), wrap="none")
        v_scroll = ttk.Scrollbar(report_frame, orient="vertical", command=self.result_text.yview)
        self.result_text.configure(yscrollcommand=v_scroll.set)

        self.result_text.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

    def _browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select 3D File (STL or G-Code)",
            filetypes=[("3D Files", "*.stl *.gcode"), ("STL Mesh", "*.stl"), ("G-Code Toolpath", "*.gcode"), ("All files", "*.*")],
            initialdir=os.path.join(os.getcwd(), "models"),
        )
        if filename:
            self.file_path_var.set(filename)

    def _run_analysis(self):
        file_path = self.file_path_var.get().strip()
        if not file_path or not os.path.exists(file_path):
            messagebox.showerror("Error", "Please select a valid file first.")
            return

        self.is_gcode_mode = file_path.lower().endswith(".gcode")
        self.result_text.delete("1.0", tk.END)

        try:
            if self.is_gcode_mode:
                self.gcode_parser = GCodeParser(file_path)
                self.gcode_stats = self.gcode_parser.parse()
                s = self.gcode_stats
                lines = [
                    "=== G-CODE TOOLPATH PROFILE ===",
                    f"Target File:        {s.file_name}",
                    f"Total Sliced Layers: {s.total_layers}",
                    f"Print Segments (G1): {s.total_print_moves:,}",
                    f"Travel Moves (G0):   {s.total_travel_moves:,}",
                    f"Extruded Filament:   {s.filament_extruded_mm / 1000.0:.2f} meters",
                    f"Bounding Size (XYZ): {s.dimensions[0]:.2f} x {s.dimensions[1]:.2f} x {s.dimensions[2]:.2f} mm",
                ]
            else:
                analyzer = STLAnalyzer(
                    file_path=file_path,
                    wall_thickness_mm=self.wall_thickness_var.get(),
                    overhang_threshold_deg=self.overhang_angle_var.get(),
                    auto_align_to_bed=self.auto_bed_var.get(),
                )
                self.current_mesh = analyzer.load_mesh()
                self.current_report = analyzer.analyze()
                r = self.current_report
                lines = [
                    "=== STL SOLID MESH PROFILE ===",
                    f"Target File:       {r.file_name}",
                    f"Watertight:        {'Yes (Manifold)' if r.is_watertight else 'No (Open Edges)'}",
                    f"Triangles / Verts: {r.face_count:,} / {r.vertex_count:,}",
                    f"Bounding Box:      {r.dimensions[0]:.2f} x {r.dimensions[1]:.2f} x {r.dimensions[2]:.2f} mm",
                    f"Surface Area:      {r.surface_area:.2f} mm²",
                    f"Overhang Ratio:    {r.overhang_percentage:.2f}% of faces (>{self.overhang_angle_var.get()}°)",
                ]
                if r.volume_cm3 is not None:
                    lines.append(f"Solid Volume:      {r.volume_cm3:.2f} cm³")
                    lines.append("-" * 52)
                    lines.append(f"{'Material':<8} | {'Infill':<7} | {'Weight (g)':<11} | {'Length (m)':<10}")
                    lines.append("-" * 52)
                    for item in r.consumption_table:
                        lines.append(
                            f"{item.material:<8} | {f'{item.infill_percentage}%':<7} | "
                            f"{item.weight_grams:<11.2f} | {item.length_meters:<10.2f}"
                        )

            self.result_text.insert(tk.END, "\n".join(lines))
            self.visualize_btn.config(state="normal")

        except Exception as e:
            messagebox.showerror("Analysis Error", f"Failed to process file:\n{e}")

    def _launch_visualizer(self):
        visualizer = ModelVisualizer()
        if self.is_gcode_mode and self.gcode_parser:
            visualizer.render_gcode(self.gcode_parser, self.gcode_stats)
        elif self.current_mesh is not None and self.current_report is not None:
            visualizer.render(self.current_mesh, self.current_report)