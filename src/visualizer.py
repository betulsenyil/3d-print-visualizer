import numpy as np
import pyvista as pv
import trimesh
from .analyzer import MeshReport
from .gcode_parser import GCodeParser, GCodeStats


class ModelVisualizer:
    def __init__(self, window_size=(1024, 768), theme_bg="#1e1e24"):
        self.window_size = window_size
        self.theme_bg = theme_bg

    def render(self, mesh: trimesh.Trimesh, report: MeshReport):
        """Renders 3D STL mesh with dynamic Z-slice slider and overhang detection."""
        plotter = pv.Plotter(window_size=self.window_size)
        plotter.set_background(self.theme_bg)

        pv_mesh = pv.wrap(mesh)
        overhang_scalars = np.zeros(pv_mesh.n_cells, dtype=np.int32)
        if len(report.overhang_face_indices) > 0:
            overhang_scalars[report.overhang_face_indices] = 1
        pv_mesh.cell_data["Overhang"] = overhang_scalars

        z_min, z_max = float(pv_mesh.bounds[4]), float(pv_mesh.bounds[5])
        z_margin = (z_max - z_min) * 0.001

        plotter.add_mesh(pv_mesh, style="wireframe", color="#3a3a4c", opacity=0.25, line_width=0.5)

        clipped_actor = plotter.add_mesh(
            pv_mesh.copy(),
            scalars="Overhang",
            cmap=["#00aaff", "#ff3838"],
            show_scalar_bar=False,
            show_edges=True,
            edge_color="#003355",
            line_width=0.5,
            smooth_shading=True,
            specular=0.5,
            specular_power=15,
        )

        initial_slice = pv_mesh.slice(normal=[0, 0, 1], origin=[0, 0, z_max])
        slice_actor = plotter.add_mesh(initial_slice, color="#ffeaa7", line_width=3.0, render_lines_as_tubes=True)

        plotter.show_grid(color="#555555", font_size=9)
        plotter.add_axes(interactive=True)

        def slice_callback(value):
            clipped = pv_mesh.clip(normal=[0, 0, 1], origin=[0, 0, value], invert=True)
            clipped_actor.mapper.SetInputData(clipped)

            current_slice = pv_mesh.slice(normal=[0, 0, 1], origin=[0, 0, value])
            slice_actor.mapper.SetInputData(current_slice)

        plotter.add_slider_widget(
            callback=slice_callback,
            rng=[z_min, z_max + z_margin],
            value=z_max + z_margin,
            title="Layer Cut Height (Z mm)",
            pointa=(0.1, 0.08),
            pointb=(0.9, 0.08),
            style="modern",
            color="#00bcd4",
            title_color="#ffffff",
        )

        status_lines = [
            f"File: {report.file_name}",
            f"Dimensions: {report.dimensions[0]:.1f} x {report.dimensions[1]:.1f} x {report.dimensions[2]:.1f} mm",
            f"Triangles: {report.face_count:,}",
            f"Watertight: {'Yes' if report.is_watertight else 'No (Open Edges)'}",
            f"Overhang Area: {report.overhang_percentage:.1f}% (Red = Support Needed)",
        ]
        if report.volume_cm3 is not None:
            status_lines.append(f"Volume: {report.volume_cm3:.2f} cm3")
            pla_20 = next((i for i in report.consumption_table if i.material == "PLA" and i.infill_percentage == 20), None)
            if pla_20:
                status_lines.append(f"PLA (20% infill): {pla_20.weight_grams:.1f} g ({pla_20.length_meters:.1f} m)")

        plotter.add_text("\n".join(status_lines), position="upper_left", font_size=10, color="#f1f1f1", font="courier")
        plotter.show()

    def render_gcode(self, parser: GCodeParser, stats: GCodeStats):
        """Renders toolpaths line-by-line with interactive layer slider."""
        plotter = pv.Plotter(window_size=self.window_size)
        plotter.set_background(self.theme_bg)

        initial_poly = parser.to_polydata(max_layer=stats.total_layers, show_travel=False)
        toolpath_actor = plotter.add_mesh(
            initial_poly,
            scalars="Type",
            cmap=["#555555", "#ff793f"],  # Travel moves = gray, Extrusion paths = neon orange
            show_scalar_bar=False,
            line_width=2.5,
            render_lines_as_tubes=True,
        )

        plotter.show_grid(color="#555555", font_size=9)
        plotter.add_axes(interactive=True)

        def layer_callback(value):
            layer_idx = int(round(value))
            updated_poly = parser.to_polydata(max_layer=layer_idx, show_travel=False)
            toolpath_actor.mapper.SetInputData(updated_poly)

        plotter.add_slider_widget(
            callback=layer_callback,
            rng=[1, max(1, stats.total_layers)],
            value=stats.total_layers,
            title="Layer Progress (Nozzle Path)",
            pointa=(0.1, 0.08),
            pointb=(0.9, 0.08),
            style="modern",
            color="#ff793f",
            title_color="#ffffff",
        )

        status_lines = [
            f"G-code Target: {stats.file_name}",
            f"Total Layers:  {stats.total_layers}",
            f"Print Moves:   {stats.total_print_moves:,}",
            f"Travel Moves:  {stats.total_travel_moves:,}",
            f"Filament Used: {stats.filament_extruded_mm / 1000.0:.2f} m",
            f"Extents (XYZ): {stats.dimensions[0]:.1f} x {stats.dimensions[1]:.1f} x {stats.dimensions[2]:.1f} mm",
        ]
        plotter.add_text("\n".join(status_lines), position="upper_left", font_size=10, color="#f1f1f1", font="courier")
        plotter.show()