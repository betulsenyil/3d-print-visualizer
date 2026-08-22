import math
import os

os.makedirs("models", exist_ok=True)
output_path = os.path.join("models", "test_spiral.gcode")

print(f"[INFO] Generating sample spiral G-code at '{output_path}'...")

with open(output_path, "w", encoding="utf-8") as f:
    f.write("; Test Spiral Cylinder G-code\nG28\nG90\nM83\n")
    z = 0.2
    for layer in range(60):
        f.write(f"; LAYER:{layer}\n")
        f.write(f"G0 Z{z:.2f} F3000\n")
        for step in range(36):
            angle = math.radians(step * 10)
            x = 20 * math.cos(angle)
            y = 20 * math.sin(angle)
            f.write(f"G1 X{x:.3f} Y{y:.3f} E0.12 F1800\n")
        z += 0.2

print("[INFO] Sample G-code created successfully.")