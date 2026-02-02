import svgwrite
import os
import matplotlib.pyplot as plt

# write_svg.py
# Module to generate SVG profiles and preview them, now with mounting notches handling arrays safely

def save_cross_section_svg(
    points,
    filename,
    output_dir,
    width=0.3,
    height_offset=10,
    scale=10,
    margin=5,
    all_shapes=None,
    horizontal_notch_positions=None,
    vertical_notch_positions=None,
    horizontal_notch_size=(3, 50),  # (width_mm, depth_mm)
    vertical_notch_size=(3, None)   # (width_mm, depth_mm_mm)
):
    """
    Save a cross-section profile as an SVG file, including base, margins, and optional mounting notches.

    points: list of (x, z) in cm
    horizontal_notch_positions: iterable of x positions in cm where horizontal slices meet vertical (notches down)
    vertical_notch_positions: iterable of x positions in cm where vertical slices meet horizontal (notches side)
    """
    os.makedirs(output_dir, exist_ok=True)


    # Convert profile points to mm
    pts_mm = [(xi * scale, zi * scale) for xi, zi in points]
    base_mm = height_offset * scale

    # Bounding box from full outline
    full_path = []
    full_path.append((pts_mm[0][0], 0))
    full_path.append((pts_mm[0][0], base_mm))
    full_path.extend(pts_mm)
    full_path.append((pts_mm[-1][0], base_mm))
    full_path.append((pts_mm[-1][0], 0))
    full_path.append((pts_mm[0][0], 0))

    xs, ys = zip(*full_path)
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    width_mm = max_x - min_x
    height_mm = max_y - min_y

    # Create SVG with explicit size and viewBox
    dwg = svgwrite.Drawing(
        filename=os.path.join(output_dir, filename),
        size=(f"{width_mm + 2*margin}mm", f"{height_mm + 2*margin}mm"),
        viewBox=(f"{min_x - margin} {min_y - margin} {width_mm + 2*margin} {height_mm + 2*margin}")
    )

    # Draw main outline except bottom baseline
    outline_pts = []
    outline_pts.append((pts_mm[0][0], 0))
    outline_pts.append((pts_mm[0][0], base_mm))
    outline_pts.extend(pts_mm)
    outline_pts.append((pts_mm[-1][0], base_mm))
    outline_pts.append((pts_mm[-1][0], 0))
    dwg.add(dwg.polyline(outline_pts, stroke='black', fill='none', stroke_width="0.025mm"))

    # Draw baseline segments excluding horizontal notches
    if horizontal_notch_positions is not None:
        try:
            iterable = list(horizontal_notch_positions)
        except TypeError:
            iterable = [horizontal_notch_positions]
        w_mm, d_mm = horizontal_notch_size
        # Compute notch intervals
        intervals = [(pos*scale - w_mm/2, pos*scale + w_mm/2) for pos in iterable]
        intervals.sort()
        merged = []
        for start, end in intervals:
            if not merged or start > merged[-1][1]:
                merged.append([start, end])
            else:
                merged[-1][1] = max(merged[-1][1], end)
        # Draw gaps
        cursor = pts_mm[0][0]
        for start, end in merged:
            if cursor < start:
                dwg.add(dwg.line((cursor, 0), (start, 0), stroke='black', stroke_width="0.025mm"))
            cursor = end
        if cursor < pts_mm[-1][0]:
            dwg.add(dwg.line((cursor, 0), (pts_mm[-1][0], 0), stroke='black', stroke_width="0.025mm"))
    else:
        dwg.add(dwg.line((pts_mm[0][0], 0), (pts_mm[-1][0], 0), stroke='black', stroke_width="0.025mm"))

        # Draw horizontal notches (three sides only)
    if horizontal_notch_positions is not None:
        for pos_cm in iterable:
            x_center = pos_cm * scale
            x0 = x_center - w_mm/2
            y0 = 0
            notch = [(x0, y0), (x0, y0 + d_mm), (x0 + w_mm, y0 + d_mm), (x0 + w_mm, y0)]
            dwg.add(dwg.polyline(notch, stroke='black', fill='none', stroke_width="0.025mm"))

        # Draw vertical notches: open slots on convex profile
    if vertical_notch_positions is not None:
        try:
            vnode = list(vertical_notch_positions)
        except TypeError:
            vnode = [vertical_notch_positions]
        w_mm, _ = vertical_notch_size
        for pos_cm in vnode:
            # Find profile point at this position (in cm)
            closest = min(points, key=lambda p: abs(p[0] - pos_cm))
            x_mm = closest[0] * scale  # horizontal coordinate in mm
            z_mm = closest[1] * scale  # vertical coordinate in mm (convex outline)
            # Absolute notch depth from bottom (in mm)
            depth_mm = horizontal_notch_size[1]
            # Notch path: start at outline, go to absolute depth_mm, move laterally, back to outline
            notch = [
                (x_mm, z_mm),             # start on convex outline
                (x_mm, depth_mm),         # go to absolute depth
                (x_mm + w_mm, depth_mm),  # move laterally by notch width
                (x_mm + w_mm, z_mm)       # back to convex outline
            ]
            dwg.add(dwg.polyline(notch, stroke='black', fill='none', stroke_width="0.025mm"))

    # Save and collect
    dwg.save()
    if all_shapes is not None:
        all_shapes.append(full_path)
    if all_shapes is not None:
        all_shapes.append(full_path)


def plot_all_cross_sections(all_shapes, title="Exported Cross-Sections"):
    plt.figure(figsize=(10, 6))
    for shape in all_shapes:
        xs, ys = zip(*shape)
        plt.plot(xs, ys, linewidth=0.5)
    plt.gca().invert_yaxis()
    plt.title(title)
    plt.xlabel("X (mm)")
    plt.ylabel("Height from base (mm)")
    plt.grid(True)
    plt.tight_layout()
    plt.show()

