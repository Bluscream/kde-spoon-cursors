#!/usr/bin/env python3
import struct
import subprocess
import sys
import os

def make_xcursor(png_path, out_path, sizes=[24, 32, 48, 64], hotspot=(0, 0)):
    images = []
    for size in sizes:
        # Scale and pad the image to center it perfectly into a size x size transparent box
        cmd = [
            "convert", png_path,
            "-resize", f"{size}x{size}",
            "-background", "none",
            "-gravity", "center",
            "-extent", f"{size}x{size}",
            "rgba:-"
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, check=True)
            rgba_data = proc.stdout
        except subprocess.CalledProcessError as e:
            print(f"Error running convert for size {size}: {e.stderr.decode()}", file=sys.stderr)
            sys.exit(1)
        
        if len(rgba_data) != size * size * 4:
            print(f"Error: expected {size*size*4} bytes of RGBA data, got {len(rgba_data)}", file=sys.stderr)
            sys.exit(1)
        
        # Convert RGBA to BGRA (standard X11 cursor format) with premultiplied alpha
        bgra_data = bytearray(size * size * 4)
        for i in range(0, len(rgba_data), 4):
            r, g, b, a = rgba_data[i:i+4]
            # X11 cursors use premultiplied alpha:
            # Color channels must be multiplied by alpha/255
            r_pre = (r * a) // 255
            g_pre = (g * a) // 255
            b_pre = (b * a) // 255
            
            # Little-endian BGRA representation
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
    
    # Calculate Table of Contents and Chunk positions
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
        
        # Chunk header size is 36 bytes (9 uint32 fields)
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
        
    # Write the X11 cursor file
    with open(out_path, 'wb') as f:
        # Write main header
        f.write(struct.pack('<4sIII', b'Xcur', header_size, 0x00010000, len(images)))
        # Write TOC
        for entry in toc_entries:
            f.write(struct.pack('<III', entry['type'], entry['subtype'], entry['position']))
        # Write chunks
        for chunk in chunks:
            f.write(chunk)
            
    print(f"Successfully generated multi-size cursor: {out_path}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: generate_cursor.py <input_png> <output_dir>", file=sys.stderr)
        sys.exit(1)
        
    png_input = sys.argv[1]
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "left_ptr")
    
    # Hotspot is set to 0,0 (top-left tip) by default
    make_xcursor(png_input, out_file, sizes=[24, 32, 48, 64], hotspot=(0, 0))
