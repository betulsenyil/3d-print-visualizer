import os
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
import pyvista as pv


@dataclass
class ToolpathSegment:
    """Represents a discrete movement line of the 3D printer nozzle."""
    start_pos: np.ndarray  # [x, y, z]
    end_pos: np.ndarray    # [x, y, z]
    is_extruding: bool     # True = print path (G1 with E+), False = travel move (G0/G1 without E)
    layer_idx: int
    feedrate: float


@dataclass
class GCodeStats:
    file_name: str
    total_layers: int
    total_print_moves: int
    total_travel_moves: int
    filament_extruded_mm: float
    dimensions: Tuple[float, float, float]
    layer_z_heights: List[float]


class GCodeParser:
    def __init__(self, file_path: str):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"G-code file not found: {file_path}")

        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.segments: List[ToolpathSegment] = []
        self.layers: Dict[int, List[ToolpathSegment]] = {}
        self.layer_z_list: List[float] = []

    def parse(self) -> GCodeStats:
        """Parses standard RepRap/Marlin/Prusa G-code syntax into vector segments."""
        current_pos = np.array([0.0, 0.0, 0.0])
        current_e = 0.0
        current_f = 0.0
        is_relative_e = False

        current_layer_idx = 0
        total_extrusion = 0.0

        min_bounds = np.array([np.inf, np.inf, np.inf])
        max_bounds = np.array([-np.inf, -np.inf, -np.inf])

        # Regex for G-code coordinate extraction
        coord_regex = re.compile(r"([XYZFE])([-+]?[0-9]*\.?[0-9]+)")

        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                # Strip comments and whitespace
                clean_line = line.split(";")[0].strip().upper()
                if not clean_line:
                    continue

                if clean_line == "M83":
                    is_relative_e = True
                    continue
                elif clean_line == "M82":
                    is_relative_e = False
                    continue

                tokens = clean_line.split()
                cmd = tokens[0]

                if cmd in ("G0", "G1"):
                    next_pos = current_pos.copy()
                    target_e = current_e
                    extruding = False

                    matches = coord_regex.findall(clean_line)
                    for axis, val_str in matches:
                        val = float(val_str)
                        if axis == "X":
                            next_pos[0] = val
                        elif axis == "Y":
                            next_pos[1] = val
                        elif axis == "Z":
                            if val > next_pos[2] + 0.01:
                                current_layer_idx += 1
                                if val not in self.layer_z_list:
                                    self.layer_z_list.append(val)
                            next_pos[2] = val
                        elif axis == "E":
                            target_e = val
                        elif axis == "F":
                            current_f = val

                    # Check if filament was pushed forward during this linear move
                    if is_relative_e:
                        e_delta = target_e
                        if e_delta > 0.0:
                            extruding = True
                            total_extrusion += e_delta
                    else:
                        e_delta = target_e - current_e
                        if e_delta > 0.0:
                            extruding = True
                            total_extrusion += e_delta
                        current_e = target_e

                    # Only register actual spatial movements
                    if not np.allclose(current_pos, next_pos):
                        segment = ToolpathSegment(
                            start_pos=current_pos.copy(),
                            end_pos=next_pos.copy(),
                            is_extruding=extruding,
                            layer_idx=current_layer_idx,
                            feedrate=current_f,
                        )
                        self.segments.append(segment)

                        if current_layer_idx not in self.layers:
                            self.layers[current_layer_idx] = []
                        self.layers[current_layer_idx].append(segment)

                        # Update bounding box
                        min_bounds = np.minimum(min_bounds, np.minimum(current_pos, next_pos))
                        max_bounds = np.maximum(max_bounds, np.maximum(current_pos, next_pos))

                        current_pos = next_pos

        # Dimension extents
        dims = (
            float(max_bounds[0] - min_bounds[0]) if len(self.segments) > 0 else 0.0,
            float(max_bounds[1] - min_bounds[1]) if len(self.segments) > 0 else 0.0,
            float(max_bounds[2] - min_bounds[2]) if len(self.segments) > 0 else 0.0,
        )

        travel_count = sum(1 for s in self.segments if not s.is_extruding)
        print_count = len(self.segments) - travel_count

        return GCodeStats(
            file_name=self.file_name,
            total_layers=len(self.layer_z_list),
            total_print_moves=print_count,
            total_travel_moves=travel_count,
            filament_extruded_mm=total_extrusion,
            dimensions=dims,
            layer_z_heights=self.layer_z_list,
        )

    def to_polydata(self, max_layer: int = -1, show_travel: bool = False) -> pv.PolyData:
        """Converts vector movements up to max_layer into a renderable PyVista PolyData lines network."""
        points = []
        lines = []
        scalars = []  # 0 = Travel move (cyan/gray), 1 = Extrusion path (orange/red)

        pt_idx = 0
        for seg in self.segments:
            if max_layer != -1 and seg.layer_idx > max_layer:
                continue

            if not seg.is_extruding and not show_travel:
                continue

            points.append(seg.start_pos)
            points.append(seg.end_pos)

            # VTK line connectivity format: [number_of_points, pt_idx_1, pt_idx_2]
            lines.extend([2, pt_idx, pt_idx + 1])
            scalars.append(1 if seg.is_extruding else 0)
            pt_idx += 2

        if not points:
            return pv.PolyData()

        poly = pv.PolyData()
        poly.points = np.array(points, dtype=np.float32)
        poly.lines = np.array(lines, dtype=np.int32)
        poly.cell_data["Type"] = np.array(scalars, dtype=np.int32)
        return poly