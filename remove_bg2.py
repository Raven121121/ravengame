#!/usr/bin/env python3
import struct, zlib, os

def process_image(input_path, output_path, threshold=40):
    print(f"Processing: {os.path.basename(input_path)}")
    
    with open(input_path, 'rb') as f:
        data = f.read()
    
    assert data[:8] == b'\x89PNG\r\n\x1a\n', "Not a PNG file"
    
    pos = 8
    width = height = bit_depth = color_type = 0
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
        elif chunk_type == b'IDAT':
            all_idat += chunk_data
        elif chunk_type == b'IEND':
            break
        
        pos += 12 + length
    
    print(f"  Size: {width}x{height}, color_type={color_type}")
    
    raw = zlib.decompress(all_idat)
    
    # Calculate bytes per pixel based on color type
    if color_type == 2:  # RGB
        bpp = 3
    elif color_type == 6:  # RGBA
        bpp = 4
    else:
        print(f"  Unsupported color type: {color_type}")
        return
    
    stride = width * bpp + 1  # +1 for filter byte
    
    expected = height * stride
    actual = len(raw)
    print(f"  Expected bytes: {expected}, Got: {actual}")
    
    if actual < expected:
        print(f"  ERROR: Not enough data")
        return
    
    pixels = bytearray()
    for y in range(height):
        row_start = y * stride + 1  # skip filter byte
        for x in range(width):
            px = row_start + x * bpp
            r = raw[px]; g = raw[px + 1]; b = raw[px + 2]
            
            if r < threshold and g < threshold and b < threshold:
                # Near-black: make fully transparent
                pixels.extend([0, 0, 0, 0])
            else:
                # Keep color, fully opaque
                pixels.extend([r, g, b, 255])
    
    # Write PNG with transparency
    def chunk(ctype, cdata):
        c = ctype + cdata
        crc = struct.pack('>I', zlib.crc32(c) & 0xffffffff)
        return struct.pack('>I', len(cdata)) + c + crc
    
    out = b'\x89PNG\r\n\x1a\n'
    out += chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    
    raw_filtered = b''
    for y in range(height):
        raw_filtered += b'\x00'  # filter None
        raw_filtered += bytes(pixels[y * width * 4:(y + 1) * width * 4])
    
    out += chunk(b'IDAT', zlib.compress(raw_filtered))
    out += chunk(b'IEND', b'')
    
    with open(output_path, 'wb') as f:
        f.write(out)
    print(f"  Output: {os.path.basename(output_path)} ({width}x{height}, RGBA)")

base = '/Users/liwenyuan/Documents/Codex/2026-07-23/wox'
for name in ['icon_pc','icon_docs','icon_trash','icon_net','icon_ie','icon_wmp','icon_qq','icon_qqmusic']:
    src = os.path.join(base, f'{name}.png')
    dst = os.path.join(base, f'{name}.png')
    if os.path.exists(src):
        process_image(src, dst, threshold=40)
print("Done!")
