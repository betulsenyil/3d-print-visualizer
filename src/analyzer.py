import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import trimesh

# Material densities in g/cm³
FILAMENT_DENSITIES: Dict[str, float] = {
    "PLA": 1.24,
    "PETG": 1.27,
    "ABS": 1.04,
}


@dataclass
class InfillEstimate:
    """Estimated filament consumption for a specific material and infill percentage."""
    material: str
    infill_percentage: int
    weight_grams: float
    length_meters: float


@dataclass
class MeshReport:
    """Stores geometric metadata, bounds, material consumption, and overhang metrics."""
    file_name: str
    is_watertight: bool
    vertex_count: int
    face_count: int
    dimensions: Tuple[float, float, float]
    surface_area: float
    volume_mm3: Optional[float]
    volume_cm3: Optional[float]
    consumption_table: List[InfillEstimate]
    overhang_face_indices: np.ndarray
    overhang_percentage: float


class STLAnalyzer:
    def __init__(
        self,
        file_path: str,
        wall_thickness_mm: float = 1.2,
        filament_diameter_mm: float = 1.75,
        overhang_threshold_deg: float = 45.0,
        auto_align_to_bed: bool = True,
    ):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")

        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.wall_thickness_mm = wall_thickness_mm
        self.filament_diameter_mm = filament_diameter_mm
        self.overhang_threshold_deg = overhang_threshold_deg
        self.auto_align_to_bed = auto_align_to_bed
        self.mesh: Optional[trimesh.Trimesh] = None

    def align_to_build_plate(self):
        """Centers the mesh on the XY plane and drops its base to Z=0."""
        if self.mesh is None:
            return

        bounds = self.mesh.bounds  # [[min_x, min_y, min_z], [max_x, max_y, max_z]]
        min_bound = bounds[0]
        max_bound = bounds[1]

        # Calculate translation vector: center X and Y, set min Z to 0
        center_x = (min_bound[0] + max_bound[0]) / 2.0
        center_y = (min_bound[1] + max_bound[1]) / 2.0
        min_z = min_bound[2]

        translation_vector = np.array([-center_x, -center_y, -min_z])
        self.mesh.apply_translation(translation_vector)

    def load_mesh(self) -> trimesh.Trimesh:
        """Loads the STL file, handles scenes, and applies build-plate auto-alignment."""
        loaded = trimesh.load(self.file_path)

        if isinstance(loaded, trimesh.Scene):
            geometries = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
            self.mesh = trimesh.util.concatenate(geometries)
        else:
            self.mesh = loaded

        if self.auto_align_to_bed:
            self.align_to_build_plate()

        return self.mesh

    def detect_overhangs(self) -> Tuple[np.ndarray, float]:
        """Detects faces pointing downward steeper than the threshold angle."""
        if self.mesh is None:
            self.load_mesh()

        face_normals = self.mesh.face_normals
        downward_vector = np.array([0.0, 0.0, -1.0])

        cos_angles = np.dot(face_normals, downward_vector)
        cos_angles = np.clip(cos_angles, -1.0, 1.0)
        angles_deg = np.degrees(np.arccos(cos_angles))

        overhang_mask = angles_deg <= self.overhang_threshold_deg
        overhang_indices = np.where(overhang_mask)[0]

        total_faces = len(self.mesh.faces)
        overhang_percentage = (len(overhang_indices) / total_faces * 100.0) if total_faces > 0 else 0.0

        return overhang_indices, overhang_percentage

    def calculate_consumption(
        self,
        volume_mm3: float,
        surface_area_mm2: float,
        infill_rates: Tuple[int, ...] = (20, 50, 100)
    ) -> List[InfillEstimate]:
        estimates: List[InfillEstimate] = []
        filament_radius = self.filament_diameter_mm / 2.0
        filament_area_mm2 = np.pi * (filament_radius ** 2)

        shell_volume_mm3 = min(surface_area_mm2 * self.wall_thickness_mm, volume_mm3)
        core_volume_mm3 = max(0.0, volume_mm3 - shell_volume_mm3)

        for material, density in FILAMENT_DENSITIES.items():
            for infill in infill_rates:
                infill_factor = infill / 100.0
                effective_volume_mm3 = shell_volume_mm3 + (core_volume_mm3 * infill_factor)
                effective_volume_cm3 = effective_volume_mm3 / 1000.0

                weight_g = effective_volume_cm3 * density
                length_m = (effective_volume_mm3 / filament_area_mm2) / 1000.0

                estimates.append(
                    InfillEstimate(
                        material=material,
                        infill_percentage=infill,
                        weight_grams=weight_g,
                        length_meters=length_m,
                    )
                )

        return estimates

    def analyze(self) -> MeshReport:
        """Runs geometry integrity checks and calculates physical print estimates."""
        if self.mesh is None:
            self.load_mesh()

        is_watertight = bool(self.mesh.is_watertight)
        vertex_count = len(self.mesh.vertices)
        face_count = len(self.mesh.faces)

        extents = self.mesh.extents
        dimensions = (float(extents[0]), float(extents[1]), float(extents[2]))
        surface_area = float(self.mesh.area)

        volume_mm3 = None
        volume_cm3 = None
        consumption_table: List[InfillEstimate] = []

        if is_watertight:
            volume_mm3 = float(self.mesh.volume)
            volume_cm3 = volume_mm3 / 1000.0
            consumption_table = self.calculate_consumption(volume_mm3, surface_area)

        overhang_indices, overhang_percentage = self.detect_overhangs()

        return MeshReport(
            file_name=self.file_name,
            is_watertight=is_watertight,
            vertex_count=vertex_count,
            face_count=face_count,
            dimensions=dimensions,
            surface_area=surface_area,
            volume_mm3=volume_mm3,
            volume_cm3=volume_cm3,
            consumption_table=consumption_table,
            overhang_face_indices=overhang_indices,
            overhang_percentage=overhang_percentage,
        )