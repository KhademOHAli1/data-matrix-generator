#!/usr/bin/env python3
"""
Data Matrix Code Generator with SVG Export
Generates Data Matrix 2D barcodes and exports them as SVG files.
"""

import argparse
from typing import List, Tuple


class DataMatrixEncoder:
    """Data Matrix encoder using ECC200 standard."""
    
    SYMBOL_SIZES = [
        (10, 10, 3, 5),
        (12, 12, 5, 7),
        (14, 14, 8, 10),
        (16, 16, 12, 12),
        (18, 18, 18, 14),
        (20, 20, 22, 18),
        (22, 22, 30, 20),
        (24, 24, 36, 24),
        (26, 26, 44, 28),
        (32, 32, 62, 36),
        (36, 36, 86, 42),
        (40, 40, 114, 48),
        (44, 44, 144, 56),
        (48, 48, 174, 68),
    ]
    
    def __init__(self):
        self.matrix = []
        self.rows = 0
        self.cols = 0
    
    def _select_symbol_size(self, data_length: int) -> Tuple[int, int, int, int]:
        for size in self.SYMBOL_SIZES:
            if size[2] >= data_length:
                return size
        raise ValueError(f"Data too long (max ~174 characters)")
    
    def _encode_ascii(self, data: str) -> List[int]:
        codewords = []
        i = 0
        while i < len(data):
            char = data[i]
            if i + 1 < len(data) and char.isdigit() and data[i + 1].isdigit():
                value = int(data[i:i+2]) + 130
                codewords.append(value)
                i += 2
            elif 0 <= ord(char) <= 127:
                codewords.append(ord(char) + 1)
                i += 1
            else:
                codewords.append(235)
                codewords.append(ord(char) - 127)
                i += 1
        return codewords
    
    def _add_padding(self, codewords: List[int], target_length: int) -> List[int]:
        if len(codewords) < target_length:
            codewords.append(129)
        
        position = len(codewords) + 1
        while len(codewords) < target_length:
            pad = 129 + ((149 * position) % 253) + 1
            if pad > 254:
                pad -= 254
            codewords.append(pad)
            position += 1
        
        return codewords
    
    def _generate_reed_solomon(self, data: List[int], num_error: int) -> List[int]:
        gf_exp = [1] * 512
        gf_log = [0] * 256
        
        x = 1
        for i in range(255):
            gf_exp[i] = x
            gf_log[x] = i
            x <<= 1
            if x >= 256:
                x ^= 301
        
        for i in range(255, 512):
            gf_exp[i] = gf_exp[i - 255]
        
        def gf_mult(a, b):
            if a == 0 or b == 0:
                return 0
            return gf_exp[gf_log[a] + gf_log[b]]
        
        gen = [1]
        for i in range(num_error):
            new_gen = [0] * (len(gen) + 1)
            for j, coef in enumerate(gen):
                new_gen[j + 1] ^= coef
                new_gen[j] ^= gf_mult(coef, gf_exp[i])
            gen = new_gen
        
        result = [0] * num_error
        for byte in data:
            factor = byte ^ result[0]
            result = result[1:] + [0]
            for i in range(num_error):
                result[i] ^= gf_mult(factor, gen[num_error - 1 - i])
        
        return result
    
    def _create_matrix(self, rows: int, cols: int) -> List[List[int]]:
        matrix = [[-1] * cols for _ in range(rows)]
        
        for i in range(rows):
            matrix[i][0] = 1
        for j in range(cols):
            matrix[rows - 1][j] = 1
        
        for j in range(cols):
            matrix[0][j] = (j + 1) % 2
        for i in range(rows):
            matrix[i][cols - 1] = (i + 1) % 2
        
        return matrix
    
    def _place_codewords(self, matrix: List[List[int]], codewords: List[int], 
                         rows: int, cols: int):
        data_rows = rows - 2
        data_cols = cols - 2
        
        bits = []
        for cw in codewords:
            for i in range(7, -1, -1):
                bits.append((cw >> i) & 1)
        
        bit_idx = 0
        positions = []
        
        for diag in range(data_rows + data_cols - 1):
            if diag % 2 == 0:
                for i in range(max(0, diag - data_cols + 1), min(diag + 1, data_rows)):
                    positions.append((i, diag - i))
            else:
                for i in range(min(diag, data_rows - 1), max(-1, diag - data_cols), -1):
                    positions.append((i, diag - i))
        
        for idx, (r, c) in enumerate(positions):
            if idx < len(bits) and 0 <= r < data_rows and 0 <= c < data_cols:
                matrix[r + 1][c + 1] = bits[idx]
        
        for i in range(rows):
            for j in range(cols):
                if matrix[i][j] == -1:
                    matrix[i][j] = 0
    
    def encode(self, data: str) -> List[List[int]]:
        if not data:
            raise ValueError("Data cannot be empty")
        
        codewords = self._encode_ascii(data)
        rows, cols, data_cap, error_cap = self._select_symbol_size(len(codewords))
        self.rows = rows
        self.cols = cols
        
        codewords = self._add_padding(codewords, data_cap)
        error_codewords = self._generate_reed_solomon(codewords, error_cap)
        all_codewords = codewords + error_codewords
        
        self.matrix = self._create_matrix(rows, cols)
        self._place_codewords(self.matrix, all_codewords, rows, cols)
        
        return self.matrix


class SVGExporter:
    """Export Data Matrix as SVG."""
    
    def __init__(self, module_size: int = 10, quiet_zone: int = 2, 
                 foreground: str = "#000000", background: str = "#FFFFFF"):
        self.module_size = module_size
        self.quiet_zone = quiet_zone
        self.foreground = foreground
        self.background = background
    
    def export(self, matrix: List[List[int]], filename: str) -> str:
        svg_content = self.export_string(matrix)
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(svg_content)
        return svg_content
    
    def export_string(self, matrix: List[List[int]]) -> str:
        rows = len(matrix)
        cols = len(matrix[0]) if rows > 0 else 0
        
        width = (cols + 2 * self.quiet_zone) * self.module_size
        height = (rows + 2 * self.quiet_zone) * self.module_size
        
        svg_parts = [
            f'<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
            f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'  <rect width="100%" height="100%" fill="{self.background}"/>',
            f'  <g fill="{self.foreground}">'
        ]
        
        for row_idx, row in enumerate(matrix):
            for col_idx, cell in enumerate(row):
                if cell == 1:
                    x = (col_idx + self.quiet_zone) * self.module_size
                    y = (row_idx + self.quiet_zone) * self.module_size
                    svg_parts.append(
                        f'    <rect x="{x}" y="{y}" '
                        f'width="{self.module_size}" height="{self.module_size}"/>'
                    )
        
        svg_parts.extend(['  </g>', '</svg>'])
        return '\n'.join(svg_parts)


def generate_datamatrix(data: str, filename: str = "datamatrix.svg",
                        module_size: int = 10, quiet_zone: int = 2,
                        foreground: str = "#000000", background: str = "#FFFFFF") -> str:
    """
    Generate a Data Matrix barcode and save as SVG.
    
    Args:
        data: The text/data to encode
        filename: Output SVG filename
        module_size: Size of each module in pixels
        quiet_zone: Number of modules for quiet zone border
        foreground: Color of dark modules (hex)
        background: Color of light modules (hex)
    
    Returns:
        Path to the generated SVG file
    """
    encoder = DataMatrixEncoder()
    matrix = encoder.encode(data)
    
    exporter = SVGExporter(module_size, quiet_zone, foreground, background)
    exporter.export(matrix, filename)
    
    print(f"✓ Generated: {filename}")
    print(f"  Data: '{data[:50]}{'...' if len(data) > 50 else ''}'")
    print(f"  Size: {encoder.cols}×{encoder.rows} modules")
    
    return filename


def main():
    parser = argparse.ArgumentParser(
        description="Generate Data Matrix barcodes as SVG",
        epilog="Example: python datamatrix_generator.py \"Hello World\" -o hello.svg"
    )
    
    parser.add_argument("data", help="Text or data to encode")
    parser.add_argument("-o", "--output", default="datamatrix.svg", help="Output filename")
    parser.add_argument("-s", "--size", type=int, default=10, help="Module size in pixels")
    parser.add_argument("--fg", default="#000000", help="Foreground color")
    parser.add_argument("--bg", default="#FFFFFF", help="Background color")
    
    args = parser.parse_args()
    
    generate_datamatrix(
        data=args.data,
        filename=args.output,
        module_size=args.size,
        foreground=args.fg,
        background=args.bg
    )


if __name__ == "__main__":
    main()
