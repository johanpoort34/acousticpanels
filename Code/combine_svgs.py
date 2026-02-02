import glob
import os
import xml.etree.ElementTree as ET
import cairosvg

def combine_svgs(
    input_dir,
    output_filename,
    gap_mm=1,
    margin_mm=5,
    output_dir=None,
    export_pdf=False,
    pdf_filename=None
):
    """
    Combine all .svg files in input_dir into a single SVG,
    stacked vertically with gap_mm between them, margin_mm
    of blank space around the outer edges, and full viewBox
    so nothing is clipped.
    Optionally export the combined SVG as a PDF using cairosvg.
    """
    # Setup output directory
    if output_dir is None:
        output_dir = os.path.abspath("output_svgs")
    os.makedirs(output_dir, exist_ok=True)

    files = sorted(glob.glob(os.path.join(input_dir, "*.svg")))
    if not files:
        raise ValueError(f"No SVG files found in {input_dir!r}")

    # ---- 1) parse each child SVG's viewBox or width/height ----
    entries = []
    max_w = 0.0
    total_h = 0.0

    for fn in files:
        tree = ET.parse(fn)
        root = tree.getroot()

        vb = root.get('viewBox')
        if vb:
            min_x, min_y, w, h = map(float, vb.split())
        else:
            min_x, min_y = 0.0, 0.0
            w = float(root.get('width').rstrip('mm'))
            h = float(root.get('height').rstrip('mm'))

        entries.append({
            'root': root,
            'min_x': min_x,
            'min_y': min_y,
            'w': w,
            'h': h,
        })

        max_w = max(max_w, w)
        total_h += h

    # account for gaps between shapes
    total_h += gap_mm * (len(entries) - 1)

    # ---- 2) compute master canvas size ----
    canvas_w = max_w + 2 * margin_mm
    canvas_h = total_h + 2 * margin_mm

    master = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': f'{canvas_w}mm',
        'height': f'{canvas_h}mm',
        'viewBox': f'0 0 {canvas_w} {canvas_h}'
    })

    # ---- 3) stack & center each child, adjusting for its min_x/min_y ----
    y_cursor = 0.0
    for entry in entries:
        root = entry['root']
        min_x, min_y, w, h = entry['min_x'], entry['min_y'], entry['w'], entry['h']

        g = ET.SubElement(master, 'g')

        x_off = margin_mm + (max_w - w) / 2.0 - min_x
        y_off = margin_mm + y_cursor - min_y
        g.set('transform', f'translate({x_off},{y_off})')

        for elem in list(root):
            g.append(elem)

        y_cursor += h + gap_mm

    # ---- 4) write out SVG ----
    svg_out_path = os.path.join(output_dir, output_filename)
    ET.ElementTree(master).write(
        svg_out_path,
        encoding='utf-8',
        xml_declaration=True
    )
    print(f"Combined {len(entries)} SVGs into {svg_out_path}")

    # ---- 5) optionally export to PDF ----
    if export_pdf:
        if not pdf_filename:
            # derive PDF name from SVG name
            base, _ = os.path.splitext(output_filename)
            pdf_filename = f"{base}.pdf"
        pdf_out_path = os.path.join(output_dir, pdf_filename)

        # Use cairosvg to convert
        cairosvg.svg2pdf(url=svg_out_path, write_to=pdf_out_path)
        print(f"Exported combined SVG to PDF: {pdf_out_path}")

    return svg_out_path  # and optionally pdf_out_path if needed


if __name__ == '__main__':
    # Example usage:
    combine_svgs(
        input_dir='svgs',
        output_filename='combined.svg',
        gap_mm=2,
        margin_mm=10,
        export_pdf=True,
        pdf_filename='combined_output.pdf'
    )
