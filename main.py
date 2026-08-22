import argparse
import os
import sys
import tkinter as tk
import trimesh
from src.analyzer import STLAnalyzer
from src.gui import VisualizerApp
from src.visualizer import ModelVisualizer


def create_sample_stl(output_path: str):
    """Generates a sample 3D mesh if no custom STL is provided."""
    print(f"[INFO] Generating sample torus mesh at '{output_path}'...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    sample = trimesh.creation.torus(major_radius=25.0, minor_radius=8.0)
    sample.export(output_path)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="3D Print Pre-flight Visualizer & Mesh Geometry Analyzer",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-f",
        "--file",
        type=str,
        default=None,
        help="Path to STL file (if provided, launches CLI preview directly)",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Force CLI mode instead of launching Desktop GUI",
    )
    return parser.parse_args()


def run_cli_mode(file_path: str):
    if not os.path.exists(file_path):
        print(f"[ERROR] Target file not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    analyzer = STLAnalyzer(file_path)
    mesh = analyzer.load_mesh()
    report = analyzer.analyze()

    visualizer = ModelVisualizer()
    visualizer.render(mesh, report)


def main():
    args = parse_arguments()
    sample_path = os.path.join("models", "sample.stl")

    if not os.path.exists(sample_path):
        create_sample_stl(sample_path)

    # Launch in CLI mode if an explicit file or --cli flag is passed
    if args.cli or args.file:
        target = args.file if args.file else sample_path
        run_cli_mode(target)
    else:
        # Default: Launch GUI Dashboard
        root = tk.Tk()
        app = VisualizerApp(root)
        root.mainloop()


if __name__ == "__main__":
    main()