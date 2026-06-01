#!/usr/bin/env python3
import struct
import os
import sys
import subprocess
import json

def extract_highest_res_xcursor(cursor_path, out_png_path):
    if not os.path.exists(cursor_path):
        return None
        
    with open(cursor_path, 'rb') as f:
        # Read header
        header_data = f.read(16)
        if len(header_data) < 16:
            return None
        magic, header_size, version, ntoc = struct.unpack('<4sIII', header_data)
        if magic != b'Xcur':
            return None
            
        # Read TOC
        tocs = []
        for _ in range(ntoc):
            toc_data = f.read(12)
            if len(toc_data) < 12:
                break
            ctype, subtype, position = struct.unpack('<III', toc_data)
            if ctype == 0xfffd0002: # Image type
                tocs.append({'size': subtype, 'pos': position})
                
        if not tocs:
            return None
            
        # Find the highest resolution TOC
        highest_toc = max(tocs, key=lambda x: x['size'])
        
        # Seek to chunk
        f.seek(highest_toc['pos'])
        chunk_header_data = f.read(36)
        if len(chunk_header_data) < 36:
            return None
            
        c_header, c_type, c_size, c_version, width, height, xhot, yhot, delay = struct.unpack('<IIIIIIIII', chunk_header_data)
        
        # Read pixel data
        pixel_bytes = f.read(width * height * 4)
        if len(pixel_bytes) != width * height * 4:
            return None
            
        # Un-premultiply alpha and convert BGRA to RGBA
        rgba_data = bytearray(width * height * 4)
        for i in range(0, len(pixel_bytes), 4):
            b, g, r, a = pixel_bytes[i:i+4]
            if a > 0:
                r_orig = min(255, (r * 255) // a)
                g_orig = min(255, (g * 255) // a)
                b_orig = min(255, (b * 255) // a)
            else:
                r_orig, g_orig, b_orig = 0, 0, 0
                
            rgba_data[i] = r_orig
            rgba_data[i+1] = g_orig
            rgba_data[i+2] = b_orig
            rgba_data[i+3] = a
            
        # Convert raw RGBA to PNG using ImageMagick
        cmd = [
            "convert",
            "-size", f"{width}x{height}",
            "-depth", "8",
            "rgba:-",
            out_png_path
        ]
        proc = subprocess.run(cmd, input=bytes(rgba_data), capture_output=True)
        if proc.returncode != 0:
            print(f"Error converting {os.path.basename(cursor_path)} to PNG: {proc.stderr.decode()}", file=sys.stderr)
            return None
            
        print(f"Extracted {os.path.basename(cursor_path)} ({width}x{height}, hotspot: {xhot},{yhot})")
        return {
            'width': width,
            'height': height,
            'xhot': xhot,
            'yhot': yhot
        }

if __name__ == '__main__':
    src_dir = "/usr/share/icons/breeze_cursors/cursors"
    dest_dir = "/home/blu/Pictures/spoon-pack-edit"
    os.makedirs(dest_dir, exist_ok=True)
    
    # Load existing hotspots if any to prevent losing custom ones (like left_ptr)
    hotspots_file = os.path.join(dest_dir, "hotspots.json")
    hotspots = {}
    if os.path.exists(hotspots_file):
        try:
            with open(hotspots_file, 'r') as f:
                hotspots = json.load(f)
        except Exception:
            pass
            
    # Re-copy the user's edited spoon to left_ptr.png only if it doesn't exist
    left_ptr_png = os.path.join(dest_dir, "left_ptr.png")
    if not os.path.exists(left_ptr_png):
        spoon_src = "/home/blu/Pictures/spoon.png"
        if os.path.exists(spoon_src):
            subprocess.run(["cp", spoon_src, left_ptr_png])
            print("Initialized left_ptr.png from spoon.png!")
            
    # Enforce left_ptr custom hotspot as 0,0 since it's the spoon pointer tip
    hotspots['left_ptr'] = {'xhot': 0, 'yhot': 0, 'size': 96}
    
    # Iterate through all non-symlink files in default cursors
    for fname in os.listdir(src_dir):
        fpath = os.path.join(src_dir, fname)
        if os.path.islink(fpath) or not os.path.isfile(fpath):
            continue
            
        out_png = os.path.join(dest_dir, f"{fname}.png")
        
        # Don't overwrite left_ptr if it's already there (user's custom spoon!)
        if fname == "left_ptr" and os.path.exists(out_png):
            print("Skipping extraction of default left_ptr to protect your edited spoon cursor.")
            continue
            
        meta = extract_highest_res_xcursor(fpath, out_png)
        if meta and fname != "left_ptr":
            hotspots[fname] = {
                'xhot': meta['xhot'],
                'yhot': meta['yhot'],
                'size': meta['width']
            }
            
    # Save the hotspots mapping
    with open(hotspots_file, 'w') as f:
        json.dump(hotspots, f, indent=2)
    print(f"Saved hotspots metadata map to {hotspots_file}")
