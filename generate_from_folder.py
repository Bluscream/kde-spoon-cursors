#!/usr/bin/env python3
import struct
import sys
import os
import subprocess

def load_rgba_from_png(png_path, size):
    # Use magick/convert to get raw RGBA bytes from the edited file
    cmd = [
        "convert", png_path,
        "-resize", f"{size}x{size}!",  # Force exact size just in case the user changed dimensions
        "rgba:-"
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True)
        rgba_data = proc.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error reading {png_path}: {e.stderr.decode()}", file=sys.stderr)
        sys.exit(1)
        
    if len(rgba_data) != size * size * 4:
        print(f"Error: expected {size*size*4} bytes from {png_path}, got {len(rgba_data)}", file=sys.stderr)
        sys.exit(1)
    return rgba_data

def make_xcursor_from_sources(src_dir, out_path, sizes=[24, 32, 48, 64], hotspot=(0, 0)):
    images = []
    for size in sizes:
        png_path = os.path.join(src_dir, f"spoon_{size}.png")
        if not os.path.exists(png_path):
            print(f"Error: Required file {png_path} not found!", file=sys.stderr)
            sys.exit(1)
            
        rgba_data = load_rgba_from_png(png_path, size)
        
        # Convert RGBA to BGRA with premultiplied alpha
        bgra_data = bytearray(size * size * 4)
        for i in range(0, len(rgba_data), 4):
            r, g, b, a = rgba_data[i:i+4]
            r_pre = (r * a) // 255
            g_pre = (g * a) // 255
            b_pre = (b * a) // 255
            
            bgra_data[i] = b_pre
            bgra_data[i+1] = g_pre
            bgra_data[i+2] = r_pre
            bgra_data[i+3] = a
            
        images.append({
            'size': size,
            'width': size,
            'height': size,
            'xhot': hotspot[0],
            'yhot': hotspot[1],
            'pixels': bytes(bgra_data)
        })
        
    # Standard XCursor packing
    toc_size = len(images) * 12
    header_size = 16
    
    current_pos = header_size + toc_size
    toc_entries = []
    chunks = []
    
    for img in images:
        toc_entries.append({
            'type': 0xfffd0002,
            'subtype': img['size'],
            'position': current_pos
        })
        
        chunk_header = struct.pack(
            '<IIIIIIIII',
            36,          # Header size
            0xfffd0002,  # Type
            img['size'], # Subtype (nominal size)
            1,           # Version
            img['width'],
            img['height'],
            img['xhot'],
            img['yhot'],
            0            # Delay
        )
        chunks.append(chunk_header + img['pixels'])
        current_pos += len(chunk_header) + len(img['pixels'])
        
    with open(out_path, 'wb') as f:
        f.write(struct.pack('<4sIII', b'Xcur', header_size, 0x00010000, len(images)))
        for entry in toc_entries:
            f.write(struct.pack('<III', entry['type'], entry['subtype'], entry['position']))
        for chunk in chunks:
            f.write(chunk)
            
    print(f"Successfully compiled cursor from source folder: {out_path}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: generate_from_folder.py <src_dir> <out_file>", file=sys.stderr)
        sys.exit(1)
        
    make_xcursor_from_sources(sys.argv[1], sys.argv[2], sizes=[24, 32, 48, 64], hotspot=(0, 0))
