#!/usr/bin/env python3
"""Remove near-black background from PNG images and add alpha transparency."""
import struct, zlib, os, sys

def read_png(filename):
    """Read PNG file and return (width, height, raw_pixels) where raw_pixels is RGB bytes."""
    with open(filename, 'rb') as f:
        data = f.read()
    
    # Verify PNG signature
    assert data[:8] == b'\x89PNG\r\n\x1a\n', "Not a PNG file"
    
    pos = 8
    width = height = 0
    all_idat = b''
    
    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        chunk_type = data[pos+4:pos+8]
        chunk_data = data[pos+8:pos+8+length]
        
        if chunk_type == b'IHDR':
            width = struct.unpack('>I', chunk_data[0:4])[0]
            height = struct.unpack('>I', chunk_data[4:8])[0]
            bit_depth = chunk_data[8]
            color_type = chunk_data[9]
            print(f"  Size: {width}x{height}, bit_depth={bit_depth}, color_type={color_type}")
        elif chunk_type == b'IDAT':
            all_idat += chunk_data
        elif chunk_type == b'IEND':
            break
        
        pos += 12 + length  # length + type + data + crc
    
    # Decompress pixel data
    raw = zlib.decompress(all_idat)
    
    return width, height, raw

def write_png(filename, width, height, raw_rgba):
    """Write PNG from raw RGBA pixel data."""
    def make_chunk(chunk_type, data):
        chunk = chunk_type + data
        crc = struct.pack('>I', zlib.crc32(chunk) & 0xffffffff)
        return struct.pack('>I', len(data)) + chunk + crc
    
    # IHDR
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)  # 8-bit RGBA
    header = b'\x89PNG\r\n\x1a\n'
    header += make_chunk(b'IHDR', ihdr)
    
    # IDAT - filter byte (None) + pixel data
    raw_filtered = b''
    for y in range(height):
        raw_filtered += b'\x00'  # filter None
        row_start = y * width * 4
        raw_filtered += raw_rgba[row_start:row_start + width * 4]
    
    compressed = zlib.compress(raw_filtered)
    header += make_chunk(b'IDAT', compressed)
    header += make_chunk(b'IEND', b'')
    
    with open(filename, 'wb') as f:
        f.write(header)

def process_image(input_path, output_path, threshold=40):
    """Process a PNG: make near-black pixels transparent."""
    print(f"Processing: {os.path.basename(input_path)}")
    w, h, raw_rgb = read_png(input_path)
    
    # raw_rgb is the uncompressed scanlines with filter bytes
    # Expected format: RGBA (color_type=6) or RGB (color_type=2)
    
    # The raw data has filter bytes before each row
    bytes_per_pixel = 4 if len(raw_rgb) > w * h * 3 else 3
    stride = w * bytes_per_pixel + 1  # +1 for filter byte per row
    
    pixels = bytearray()
    for y in range(h):
        row_start = y * stride + 1  # skip filter byte
        for x in range(w):
            px = row_start + x * bytes_per_pixel
            r = raw_rgb[px]
            g = raw_rgb[px + 1]
            b = raw_rgb[px + 2]
            
            # Check if pixel is near-black
            if r < threshold and g < threshold and b < threshold:
                pixels.extend([r, g, b, 0])  # transparent
            else:
                pixels.extend([r, g, b, 255])  # opaque
    
    write_png(output_path, w, h, bytes(pixels))
    print(f"  Output: {os.path.basename(output_path)}")

if __name__ == '__main__':
    icons = ['icon_pc', 'icon_docs', 'icon_trash', 'icon_net', 
             'icon_ie', 'icon_wmp', 'icon_qq', 'icon_qqmusic']
    base = '/Users/liwenyuan/Documents/Codex/2026-07-23/wox'
    
    for name in icons:
        src = os.path.join(base, f'{name}.png')
        dst = os.path.join(base, f'{name}.png')
        if os.path.exists(src):
            try:
                process_image(src, dst, threshold=40)
            except Exception as e:
                print(f"  Error: {e}")
        else:
            print(f"  {src} not found")
    print("Done!")
