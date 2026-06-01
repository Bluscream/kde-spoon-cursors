#!/usr/bin/env python3
import struct
import sys
import os
import subprocess
import json

def make_xcursor(png_path, out_path, sizes=[24, 32, 48, 64], original_hotspot=(0, 0), original_size=96):
    images = []
    for size in sizes:
        # Scale the master PNG to size x size.
        cmd = [
            "convert", png_path,
            "-resize", f"{size}x{size}!",
            "rgba:-"
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, check=True)
            rgba_data = proc.stdout
        except subprocess.CalledProcessError as e:
            print(f"Error scaling {png_path} to {size}x{size}: {e.stderr.decode()}", file=sys.stderr)
            sys.exit(1)
            
        if len(rgba_data) != size * size * 4:
            print(f"Error: expected {size*size*4} bytes, got {len(rgba_data)}", file=sys.stderr)
            sys.exit(1)
            
        # Scale hotspot coordinates dynamically relative to original design canvas size
        x_hot = (original_hotspot[0] * size) // original_size
        y_hot = (original_hotspot[1] * size) // original_size
        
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
            'xhot': x_hot,
            'yhot': y_hot,
            'pixels': bytes(bgra_data)
        })
        
    # Write XCursor format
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
            
    print(f"Compiled: {os.path.basename(out_path)} (Hotspot: {x_hot},{y_hot} for {sizes[-1]}x{sizes[-1]})")

def build_theme(src_dir, theme_dir):
    cursors_dir = os.path.join(theme_dir, "cursors")
    os.makedirs(cursors_dir, exist_ok=True)
    
    # Load hotspots mapping
    hotspots_file = os.path.join(src_dir, "hotspots.json")
    hotspots = {}
    if os.path.exists(hotspots_file):
        with open(hotspots_file, 'r') as f:
            hotspots = json.load(f)
            
    compiled_names = set()
    
    # Compile each master PNG file in the edit directory
    for fname in os.listdir(src_dir):
        if not fname.endswith(".png"):
            continue
            
        name = os.path.splitext(fname)[0]
        png_path = os.path.join(src_dir, fname)
        out_path = os.path.join(cursors_dir, name)
        
        # Look up hotspot meta
        meta = hotspots.get(name, {'xhot': 0, 'yhot': 0, 'size': 96})
        original_hotspot = (meta['xhot'], meta['yhot'])
        original_size = meta.get('size', 96)
        
        make_xcursor(png_path, out_path, original_hotspot=original_hotspot, original_size=original_size)
        compiled_names.add(name)
        
        # If it's the left_ptr, create standard pointer symlinks (we will also add default and arrow to compiled_names)
        if name == "left_ptr":
            for link in ["default", "arrow", "top_left_arrow"]:
                link_path = os.path.join(cursors_dir, link)
                if os.path.exists(link_path) or os.path.islink(link_path):
                    os.remove(link_path)
                os.symlink("left_ptr", link_path)
                compiled_names.add(link)
                print(f"Created symlink: {link} -> left_ptr")
        
    # Replicate all symlinks from the system's default Breeze cursors theme 
    # to guarantee compatibility and seamless mapping of all cursor aliases.
    sys_cursors_dir = "/usr/share/icons/breeze_cursors/cursors"
    if os.path.exists(sys_cursors_dir):
        print("Replicating default cursor theme alias symlinks...")
        for fname in os.listdir(sys_cursors_dir):
            fpath = os.path.join(sys_cursors_dir, fname)
            if os.path.islink(fpath):
                # Protect any real files or custom symlinks we already compiled
                if fname in compiled_names:
                    continue
                target = os.readlink(fpath)
                link_path = os.path.join(cursors_dir, fname)
                
                if os.path.exists(link_path) or os.path.islink(link_path):
                    os.remove(link_path)
                os.symlink(target, link_path)

if __name__ == '__main__':
    src_dir = "/home/blu/Pictures/spoon-pack-edit"
    theme_dir = "/home/blu/.local/share/icons/SpoonCursor"
    
    print(f"Compiling custom theme from {src_dir} into {theme_dir}...")
    build_theme(src_dir, theme_dir)
    print("Theme successfully rebuilt!")
