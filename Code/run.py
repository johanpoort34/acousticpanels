import os
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from write_svg import save_cross_section_svg, plot_all_cross_sections
from combine_svgs import combine_svgs

# Parameters
shape_type = "superparabolic"  # "cosine", "parabolic", or "circular"
panel_width = 95.0   # cm (X dimension)
panel_height = 135.0  # cm (Y dimension)
min_thickness = 10.0   # cm
max_thickness = 15.0   # cm
resolution = 200       # points per axis
num_vertical = 4      # number of vertical strips (along Y)
num_horizontal = 4     # number of horizontal strips (along X)
cross_section_margin = 20.0  # cm margin from each edge
tip_width = 0.3       # cm, for strip width annotation
output_dir = "output_svgs/individual_svgs"
combined_filename = "combined_slices.svg"
spacing_cm = 0.2       # cm between slices in combined SVG
all_shapes = []

# Generate rectangular grid
x = np.linspace(-panel_width/2, panel_width/2, int(resolution))
y = np.linspace(-panel_height/2, panel_height/2, int(resolution))
X, Y = np.meshgrid(x, y, indexing='ij')

# Compute normalized radial coordinate for rectangular panel
denom_x, denom_y = panel_width/2, panel_height/2
R = np.sqrt((X/denom_x)**2 + (Y/denom_y)**2)
R = np.clip(R, 0, 1)

# Compute thickness profile function
def compute_profile(R, shape):
    if shape == 'cosine':
        return np.cos((np.pi * R) / 2)**2
    if shape == 'parabolic':
        return 1 - R**2
    if shape == 'circular':
        return np.sqrt(1 - R**2)
    if shape == 'superparabolic':
        n = 2.5
        return np.clip(1 - R**n, 0, 1)
    raise ValueError("shape_type must be 'cosine', 'parabolic', or 'circular'")

profile = compute_profile(R, shape_type)
Z = min_thickness + (max_thickness - min_thickness) * profile

# Determine slice indices based on margins
y_min, y_max = y.min(), y.max()
desired_ys = np.linspace(y_min + cross_section_margin, y_max - cross_section_margin, num_vertical)
v_indices = [int(np.argmin(np.abs(y - val))) for val in desired_ys]

x_min, x_max = x.min(), x.max()
desired_xs = np.linspace(x_min + cross_section_margin, x_max - cross_section_margin, num_horizontal)
h_indices = [int(np.argmin(np.abs(x - val))) for val in desired_xs]

# --- Plot 1: Original 3D surface with slice lines ---
fig1 = plt.figure(figsize=(10, 7))
ax1 = fig1.add_subplot(111, projection='3d')
ax1.plot_surface(X, Y, Z, cmap='viridis', edgecolor='none', alpha=0.6)
for idx in v_indices:
    ax1.plot(np.full_like(y, x[0]), y, Z[0, idx], color='black')
    ax1.plot(x, np.full_like(x, y[idx]), Z[:, idx], color='black', linewidth=1)
for jdx in h_indices:
    ax1.plot(np.full_like(y, x[jdx]), y, Z[jdx, :], color='red', linewidth=1)
ax1.set_title(f"Original Convex Panel {panel_width}×{panel_height} cm with Slices")
ax1.set_xlabel("X (cm)")
ax1.set_ylabel("Y (cm)")
ax1.set_zlabel("Thickness (cm)")
plt.tight_layout()

# --- Plot 2: Original surface + extruded side walls, equal axes hack ---
fig2 = plt.figure(figsize=(10, 7))
ax2 = fig2.add_subplot(111, projection='3d')
ax2.plot_surface(X, Y, Z, cmap='viridis', edgecolor='none', alpha=0.6)
for idx in v_indices:
    ax2.plot(np.full_like(y, x[0]), y, Z[0, idx], color='black')
    ax2.plot(x, np.full_like(x, y[idx]), Z[:, idx], color='black', linewidth=1)
for jdx in h_indices:
    ax2.plot(np.full_like(y, x[jdx]), y, Z[jdx, :], color='red', linewidth=1)

# Build and plot the four vertical walls down to zero thickness
walls = []
# 1) y = y_min edge
X1 = np.vstack([x, x])
Y1 = np.vstack([np.full_like(x, y_min), np.full_like(x, y_min)])
Z1 = np.vstack([np.full_like(x, min_thickness), np.zeros_like(x)])
walls.append((X1, Y1, Z1))
# 2) x = x_min edge
Y2 = np.vstack([y, y])
X2 = np.vstack([np.full_like(y, x_min), np.full_like(y, x_min)])
Z2 = np.vstack([np.full_like(y, min_thickness), np.zeros_like(y)])
walls.append((X2, Y2, Z2))
# 3) y = y_max edge (reverse x)
X3 = np.vstack([x[::-1], x[::-1]])
Y3 = np.vstack([np.full_like(x, y_max), np.full_like(x, y_max)])
Z3 = np.vstack([np.full_like(x, min_thickness), np.zeros_like(x)])
walls.append((X3, Y3, Z3))
# 4) x = x_max edge (reverse y)
Y4 = np.vstack([y[::-1], y[::-1]])
X4 = np.vstack([np.full_like(y, x_max), np.full_like(y, x_max)])
Z4 = np.vstack([np.full_like(y, min_thickness), np.zeros_like(y)])
walls.append((X4, Y4, Z4))

for Xw, Yw, Zw in walls:
    ax2.plot_surface(
        Xw, Yw, Zw,
        color='lightgray',
        edgecolor='k',
        alpha=0.5,
        rcount=2,
        ccount=Zw.shape[1]
    )

# Equal‐axis hack:
# find overall center and max half‐range
x_range = X.max() - X.min()
y_range = Y.max() - Y.min()
z_range = Z.max() - 0
max_range = 0.5 * max(x_range, y_range, z_range)
mid_x = 0.5 * (X.max() + X.min())
mid_y = 0.5 * (Y.max() + Y.min())
mid_z = 0.5 * (Z.max() + 0)
ax2.set_xlim(mid_x - max_range, mid_x + max_range)
ax2.set_ylim(mid_y - max_range, mid_y + max_range)
ax2.set_zlim(mid_z - max_range, mid_z + max_range)

ax2.set_title("Convex Panel with Extruded Side Walls (Equal Axes)")
ax2.set_xlabel("X (cm)")
ax2.set_ylabel("Y (cm)")
ax2.set_zlabel("Thickness (cm)")
plt.tight_layout()

plt.show()

# --- rest of your SVG export code unchanged ---
os.makedirs(output_dir, exist_ok=True)
for fname in os.listdir(output_dir):
    if fname.lower().endswith('.svg'):
        os.remove(os.path.join(output_dir, fname))

for i, idx in enumerate(v_indices, start=1):
    profile_pts = list(zip(x, Z[:, idx]))
    save_cross_section_svg(
        profile_pts, f"vertical_slice_{i}.svg", output_dir,
        width=tip_width, height_offset=min_thickness,
        scale=10, margin=0,
        all_shapes=all_shapes,
        vertical_notch_positions=desired_xs,
    )
for j, jdx in enumerate(h_indices, start=1):
    profile_pts = list(zip(y, Z[jdx, :]))
    save_cross_section_svg(
        profile_pts, f"horizontal_slice_{j}.svg", output_dir,
        width=tip_width, height_offset=min_thickness,
        scale=10, margin=0,
        all_shapes=all_shapes,
        horizontal_notch_positions=desired_ys,
    )

plot_all_cross_sections(all_shapes)
combine_svgs(output_dir, "all_profiles.svg",
        gap_mm=2,
        margin_mm=10,
        export_pdf=True,
        pdf_filename='combined_output.pdf'
    )

