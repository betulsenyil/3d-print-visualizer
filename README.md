# 3D Print Pre-flight Inspector & Toolpath Visualizer

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python\&logoColor=white)
![STL](https://img.shields.io/badge/Format-STL-00AEEF)
![G-code](https://img.shields.io/badge/Format-G--code-FF793F)
![Interface](https://img.shields.io/badge/Interface-Tkinter%20%2B%20PyVista-6C5CE7)

A Python desktop application for inspecting STL models and visualizing G-code toolpaths before 3D printing.

The application combines geometric mesh analysis, approximate filament-consumption estimation, overhang detection, and interactive 3D visualization in a lightweight graphical interface.

## Features

### STL Analysis

* Loads and analyzes STL mesh files
* Checks whether the model is watertight/manifold
* Reports vertex and triangle counts
* Calculates the model’s bounding dimensions
* Calculates surface area
* Calculates solid volume for watertight models
* Automatically centers the model and places its base at `Z = 0`
* Detects downward-facing overhang regions using an adjustable threshold
* Highlights potential support regions in red
* Estimates filament weight and length for:

  * PLA
  * PETG
  * ABS
* Provides estimates for:

  * 20% infill
  * 50% infill
  * 100% infill

### G-code Analysis

* Parses common RepRap, Marlin, and Prusa-style G-code
* Supports linear `G0` and `G1` movements
* Supports absolute and relative extrusion modes through `M82` and `M83`
* Detects layer changes from Z-axis movements
* Reports:

  * Total layer count
  * Extrusion movements
  * Travel movements
  * Estimated extruded filament length
  * Toolpath bounding dimensions
* Displays extrusion paths in an interactive 3D viewport
* Includes a layer slider for examining print progression

### Interactive Visualization

* Rotate, pan, and zoom the model
* Inspect the model using a dynamic Z-height cutting plane
* Highlight overhang faces
* Display model axes and measurement grid
* Examine G-code paths layer by layer
* View analysis results directly inside the desktop interface

## Project Structure

```text
3d-print-visualizer-main/
├── main.py
├── generate_demo_gcode.py
├── requirements.txt
├── models/
│   ├── sample.stl
│   └── test_spiral.gcode
└── src/
    ├── analyzer.py
    ├── gcode_parser.py
    ├── gui.py
    └── visualizer.py
```

| File                       | Description                                                                 |
| -------------------------- | --------------------------------------------------------------------------- |
| `main.py`                  | Application entry point and command-line launcher                           |
| `generate_demo_gcode.py`   | Generates a sample spiral G-code file                                       |
| `src/analyzer.py`          | STL loading, geometry analysis, overhang detection, and material estimation |
| `src/gcode_parser.py`      | G-code parsing and toolpath conversion                                      |
| `src/gui.py`               | Tkinter-based desktop interface                                             |
| `src/visualizer.py`        | Interactive PyVista visualization                                           |
| `models/sample.stl`        | Sample STL model                                                            |
| `models/test_spiral.gcode` | Sample G-code toolpath                                                      |
| `requirements.txt`         | Python dependencies                                                         |

## Requirements

* Python 3.9 or newer
* A desktop environment with OpenGL support
* Tkinter
* NumPy
* Trimesh
* PyVista
* SciPy

## Installation

Open a terminal in the project directory and create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment.

### Windows Command Prompt

```bat
.venv\Scripts\activate
```

### Windows PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

### Linux or macOS

```bash
source .venv/bin/activate
```

Install the required packages:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

On some Debian or Ubuntu systems, Tkinter may need to be installed separately:

```bash
sudo apt install python3-tk
```

## Running the Application

Launch the graphical interface:

```bash
python main.py
```

The application opens in desktop GUI mode by default.

## Using the GUI

1. Click **Browse...**
2. Select an `.stl` or `.gcode` file.
3. For STL files, optionally configure:

   * Wall thickness
   * Overhang threshold
   * Automatic build-plate alignment
4. Click **Run Analysis / Parse**.
5. Review the generated report.
6. Click **Launch 3D Viewport**.
7. Use the viewport controls and slider to inspect the model or toolpath.

## Command-Line STL Preview

Open the bundled sample STL model directly:

```bash
python main.py --cli
```

Open a specific STL file:

```bash
python main.py --file path/to/model.stl
```

The short form is also supported:

```bash
python main.py -f path/to/model.stl
```

Command-line preview currently targets STL files. Use the graphical interface to analyze and visualize G-code files.

## Generating the Demo G-code

The project includes a script that generates a 60-layer spiral-cylinder toolpath:

```bash
python generate_demo_gcode.py
```

The generated file is saved as:

```text
models/test_spiral.gcode
```

To visualize it:

```bash
python main.py
```

Then select `models/test_spiral.gcode` from the application.

## Visualization Guide

### STL Mode

* Blue surfaces represent regular model geometry.
* Red surfaces represent faces detected as potential overhangs.
* The Z-height slider clips the model and displays its cross-section.
* The information panel shows model dimensions, triangle count, watertight status, overhang ratio, volume, and an example material estimate.

### G-code Mode

* Orange lines represent extrusion movements.
* The layer slider controls how much of the toolpath is displayed.
* The information panel shows layer count, print movements, travel movements, filament use, and toolpath dimensions.

## Material Estimation

Filament estimates use:

* A default filament diameter of `1.75 mm`
* The selected wall thickness
* The model’s surface area and enclosed volume
* Material density values for PLA, PETG, and ABS
* Infill levels of 20%, 50%, and 100%

Volume and material estimates are produced only when the STL mesh is watertight.

These values are approximate pre-flight estimates. Actual consumption may differ depending on slicer settings, wall count, top and bottom layers, infill pattern, supports, brims, rafts, flow calibration, and printer-specific parameters.

## Technical Notes

* STL dimensions are assumed to be expressed in millimetres.
* Overhang percentage represents the proportion of mesh faces that satisfy the selected angular threshold.
* The application analyzes existing STL and G-code files; it does not slice STL models into G-code.
* Automatic alignment centers the mesh on the XY plane and moves its lowest point to `Z = 0`.
* G-code coordinates are interpreted as absolute XYZ positions.
* Relative and absolute extrusion modes are recognized through `M83` and `M82`.
* The current parser focuses on linear `G0` and `G1` movements.
* Arc commands, printer macros, multiple extruders, and advanced firmware-specific instructions may not be fully represented.

## Main Dependencies

* [NumPy](https://numpy.org/) — numerical and vector operations
* [Trimesh](https://trimesh.org/) — mesh loading and geometric analysis
* [PyVista](https://pyvista.org/) — interactive 3D rendering
* [SciPy](https://scipy.org/) — scientific-computing support
* [Tkinter](https://docs.python.org/3/library/tkinter.html) — desktop graphical interface

## Possible Future Improvements

* Support for OBJ and 3MF files
* Area-weighted overhang measurements
* Visualization of travel movements
* G2/G3 arc-command support
* Relative XYZ positioning support
* Print-time estimation
* Support-material estimation
* Nozzle and layer-height configuration
* Exportable HTML or PDF analysis reports
* Build-volume compatibility checks
* Model repair recommendations
* Multi-extruder G-code support
* Automated tests and continuous integration

## Contributing

Contributions, issue reports, and feature suggestions are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.
3. Implement and test your changes.
4. Commit your changes with a clear message.
5. Open a pull request describing the improvement.

Please keep new functionality modular and maintain the separation between mesh analysis, G-code parsing, visualization, and the graphical interface.

## Disclaimer

This application is intended as a pre-flight inspection and educational visualization tool. Its material estimates and overhang assessments should not replace validation in a production slicer. Always review the final sliced toolpath and printer settings before starting a physical print.
