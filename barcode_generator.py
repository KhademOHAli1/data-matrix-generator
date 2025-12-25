#!/usr/bin/env python3
"""
Industrial Barcode Generator with SVG Export

Supports:
  2D Codes: QR Code, Data Matrix, PDF417, Aztec
  1D Codes: Code 128, Code 39, Code 93, Codabar, ITF, EAN-13, EAN-8, UPC-A
"""

import io
import argparse
from typing import Optional, List, Tuple
from xml.etree import ElementTree as ET

# QR Code
import qrcode
import qrcode.image.svg

# 1D Barcodes
import barcode
from barcode.writer import SVGWriter

# PDF417
from pdf417gen import encode as pdf417_encode, render_svg as pdf417_render_svg

# Data Matrix (our implementation)
from datamatrix_generator import DataMatrixEncoder, SVGExporter


class AztecEncoder:
    """
    Aztec Code encoder - Pure Python implementation.
    Used in: transport tickets, boarding passes, government IDs.
    """
    
    # Mode indicators
    MODE_UPPER = 0   # Uppercase
    MODE_LOWER = 1   # Lowercase
    MODE_DIGIT = 2   # Digits
    MODE_MIXED = 3   # Mixed
    MODE_PUNCT = 4   # Punctuation
    
    # Compact Aztec sizes: (layers, codewords, bits)
    COMPACT_SIZES = [
        (1, 17, 6),
        (2, 40, 6),
        (3, 51, 8),
        (4, 76, 8),
    ]
    
    # Full Aztec sizes
    FULL_SIZES = [
        (1, 21, 6),
        (2, 48, 6),
        (3, 60, 8),
        (4, 88, 8),
        (5, 104, 8),
        (6, 144, 8),
    ]
    
    def __init__(self):
        self.matrix = []
        self.size = 0
    
    def _to_binary(self, data: str) -> List[int]:
        """Convert string to binary representation."""
        bits = []
        for char in data:
            byte = ord(char)
            for i in range(7, -1, -1):
                bits.append((byte >> i) & 1)
        return bits
    
    def _create_finder_pattern(self, size: int, compact: bool = True) -> List[List[int]]:
        """Create the bullseye finder pattern."""
        matrix = [[0] * size for _ in range(size)]
        center = size // 2
        
        # Bullseye rings (alternating black/white)
        if compact:
            rings = [(2, 1), (1, 0), (0, 1)]  # (radius, color)
        else:
            rings = [(6, 1), (5, 0), (4, 1), (3, 0), (2, 1), (1, 0), (0, 1)]
        
        for radius, color in rings:
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) == radius or abs(dy) == radius:
                        x, y = center + dx, center + dy
                        if 0 <= x < size and 0 <= y < size:
                            matrix[y][x] = color
        
        # Center dot
        matrix[center][center] = 1
        
        return matrix
    
    def _add_orientation_marks(self, matrix: List[List[int]], size: int, compact: bool):
        """Add orientation marks to corners."""
        center = size // 2
        offset = 2 if compact else 6
        
        # Top-left: two dots
        matrix[center - offset - 1][center - offset] = 1
        matrix[center - offset][center - offset - 1] = 1
        
        # Top-right: one dot
        matrix[center - offset][center + offset + 1] = 1
        
        # Bottom-right: no dots (reference)
        
        # Bottom-left: one dot
        matrix[center + offset + 1][center - offset] = 1
    
    def _place_data(self, matrix: List[List[int]], bits: List[int], size: int, compact: bool):
        """Place data bits in spiral pattern around finder."""
        center = size // 2
        start_offset = 3 if compact else 7
        
        bit_idx = 0
        layer = 0
        
        while bit_idx < len(bits) and start_offset + layer < center:
            offset = start_offset + layer
            
            # Top edge (left to right)
            for x in range(center - offset, center + offset + 1):
                y = center - offset - 1
                if 0 <= y < size and bit_idx < len(bits):
                    matrix[y][x] = bits[bit_idx]
                    bit_idx += 1
            
            # Right edge (top to bottom)
            for y in range(center - offset, center + offset + 1):
                x = center + offset + 1
                if 0 <= x < size and bit_idx < len(bits):
                    matrix[y][x] = bits[bit_idx]
                    bit_idx += 1
            
            # Bottom edge (right to left)
            for x in range(center + offset, center - offset - 1, -1):
                y = center + offset + 1
                if 0 <= y < size and bit_idx < len(bits):
                    matrix[y][x] = bits[bit_idx]
                    bit_idx += 1
            
            # Left edge (bottom to top)
            for y in range(center + offset, center - offset - 1, -1):
                x = center - offset - 1
                if 0 <= x < size and bit_idx < len(bits):
                    matrix[y][x] = bits[bit_idx]
                    bit_idx += 1
            
            layer += 2
    
    def encode(self, data: str) -> List[List[int]]:
        """Encode data into Aztec code matrix."""
        bits = self._to_binary(data)
        
        # Determine size based on data length
        compact = len(data) < 30
        
        if compact:
            # Compact Aztec: 15x15 minimum
            self.size = 15 + (len(data) // 10) * 4
            self.size = min(27, max(15, self.size))
        else:
            # Full Aztec
            self.size = 19 + (len(data) // 20) * 4
            self.size = min(151, max(19, self.size))
        
        # Make size odd
        if self.size % 2 == 0:
            self.size += 1
        
        # Create matrix with finder pattern
        self.matrix = self._create_finder_pattern(self.size, compact)
        
        # Add orientation marks
        self._add_orientation_marks(self.matrix, self.size, compact)
        
        # Place data
        self._place_data(self.matrix, bits, self.size, compact)
        
        return self.matrix


class PDF417Encoder:
    """PDF417 encoder using pdf417gen library."""
    
    def __init__(self):
        self.columns = 0
        self.rows = 0
    
    def encode_to_svg(self, data: str, scale: int = 3, 
                      foreground: str = "#000000", 
                      background: str = "#FFFFFF") -> str:
        """Generate PDF417 as SVG."""
        # Use fewer columns for short data to ensure minimum 3 rows
        columns = min(6, max(1, len(data) // 5)) if len(data) < 20 else 6
        codes = pdf417_encode(data, columns=columns)
        
        # Render to SVG
        svg = pdf417_render_svg(codes, scale=scale, ratio=3)
        
        # Convert to string
        if isinstance(svg, bytes):
            svg_str = svg.decode('utf-8')
        elif isinstance(svg, str):
            svg_str = svg
        else:
            try:
                if isinstance(svg, ET.ElementTree):
                    root = svg.getroot()
                elif isinstance(svg, ET.Element):
                    root = svg
                else:
                    root = svg.getroot() if hasattr(svg, "getroot") else svg
                svg_bytes = ET.tostring(root, encoding='utf-8', method='xml')
                svg_str = svg_bytes.decode('utf-8')
            except Exception:
                svg_str = str(svg)
        
        # Adjust colors if needed
        if foreground != "#000000":
            svg_str = svg_str.replace('fill="black"', f'fill="{foreground}"')
            svg_str = svg_str.replace('fill="#000000"', f'fill="{foreground}"')
        
        if background != "#FFFFFF":
            svg_str = svg_str.replace('fill="white"', f'fill="{background}"')
            svg_str = svg_str.replace('fill="#FFFFFF"', f'fill="{background}"')
        
        return svg_str


class BarcodeGenerator:
    """Generate various barcode formats as SVG."""
    
    SUPPORTED_FORMATS = {
        # 2D Codes
        'qr': 'QR Code - 2D, ~4000 chars, universal',
        'datamatrix': 'Data Matrix - 2D, ~2000 chars, industrial',
        'pdf417': 'PDF417 - 2D stacked, ~1800 chars, IDs/licenses',
        'aztec': 'Aztec - 2D, ~3000 chars, tickets/boarding passes',
        # 1D Codes
        'code128': 'Code 128 - 1D, full ASCII, shipping/logistics',
        'code39': 'Code 39 - 1D, A-Z 0-9, automotive/defense',
        'codabar': 'Codabar - 1D, 0-9 +-$/:., blood banks/libraries',
        'itf': 'ITF - Interleaved 2 of 5, 1D, distribution',
        'ean13': 'EAN-13 - 1D, 12+1 digits, retail (international)',
        'ean8': 'EAN-8 - 1D, 7+1 digits, small products',
        'upca': 'UPC-A - 1D, 11+1 digits, retail (US/Canada)',
    }
    
    def __init__(self):
        self.aztec_encoder = AztecEncoder()
        self.pdf417_encoder = PDF417Encoder()
    
    def generate(self, data: str, format: str = 'qr', 
                 filename: Optional[str] = None, **kwargs) -> str:
        """
        Generate barcode in specified format.
        
        Args:
            data: Data to encode
            format: Barcode format
            filename: Output filename (optional)
            **kwargs: size, foreground, background, error_correction
        
        Returns:
            SVG string or filename
        """
        format = format.lower()
        
        generators = {
            'qr': self._generate_qr,
            'datamatrix': self._generate_datamatrix,
            'pdf417': self._generate_pdf417,
            'aztec': self._generate_aztec,
            'code128': lambda d, **kw: self._generate_1d(d, 'code128', **kw),
            'code39': lambda d, **kw: self._generate_1d(d, 'code39', **kw),
            'codabar': lambda d, **kw: self._generate_1d(d, 'codabar', **kw),
            'itf': lambda d, **kw: self._generate_1d(d, 'itf', **kw),
            'ean13': lambda d, **kw: self._generate_1d(d, 'ean13', **kw),
            'ean8': lambda d, **kw: self._generate_1d(d, 'ean8', **kw),
            'upca': lambda d, **kw: self._generate_1d(d, 'upca', **kw),
        }
        
        if format not in generators:
            raise ValueError(f"Unknown format: {format}. Supported: {list(self.SUPPORTED_FORMATS.keys())}")
        
        svg = generators[format](data, **kwargs)
        
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(svg)
            return filename
        
        return svg
    
    def _generate_qr(self, data: str, size: int = 10, 
                     foreground: str = "#000000", background: str = "#FFFFFF",
                     error_correction: str = 'M', **kwargs) -> str:
        """Generate QR code SVG."""
        ec_levels = {
            'L': qrcode.constants.ERROR_CORRECT_L,
            'M': qrcode.constants.ERROR_CORRECT_M,
            'Q': qrcode.constants.ERROR_CORRECT_Q,
            'H': qrcode.constants.ERROR_CORRECT_H,
        }
        
        qr = qrcode.QRCode(
            version=None,
            error_correction=ec_levels.get(error_correction.upper(), qrcode.constants.ERROR_CORRECT_M),
            box_size=size,
            border=2,
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        factory = qrcode.image.svg.SvgPathImage
        img = qr.make_image(image_factory=factory, 
                           fill_color=foreground, 
                           back_color=background)
        
        buffer = io.BytesIO()
        img.save(buffer)
        return buffer.getvalue().decode('utf-8')
    
    def _generate_datamatrix(self, data: str, size: int = 10,
                              foreground: str = "#000000", background: str = "#FFFFFF",
                              **kwargs) -> str:
        """Generate Data Matrix SVG."""
        encoder = DataMatrixEncoder()
        matrix = encoder.encode(data)
        exporter = SVGExporter(size, 2, foreground, background)
        return exporter.export_string(matrix)
    
    def _generate_pdf417(self, data: str, size: int = 3,
                          foreground: str = "#000000", background: str = "#FFFFFF",
                          **kwargs) -> str:
        """Generate PDF417 SVG."""
        return self.pdf417_encoder.encode_to_svg(data, size, foreground, background)
    
    def _generate_aztec(self, data: str, size: int = 8,
                        foreground: str = "#000000", background: str = "#FFFFFF",
                        **kwargs) -> str:
        """Generate Aztec code SVG."""
        matrix = self.aztec_encoder.encode(data)
        rows = len(matrix)
        cols = len(matrix[0]) if rows > 0 else 0
        
        quiet_zone = 2
        width = (cols + 2 * quiet_zone) * size
        height = (rows + 2 * quiet_zone) * size
        
        svg_parts = [
            f'<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
            f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'  <rect width="100%" height="100%" fill="{background}"/>',
            f'  <g fill="{foreground}">'
        ]
        
        for row_idx, row in enumerate(matrix):
            for col_idx, cell in enumerate(row):
                if cell == 1:
                    x = (col_idx + quiet_zone) * size
                    y = (row_idx + quiet_zone) * size
                    svg_parts.append(
                        f'    <rect x="{x}" y="{y}" width="{size}" height="{size}"/>'
                    )
        
        svg_parts.extend(['  </g>', '</svg>'])
        return '\n'.join(svg_parts)
    
    def _generate_1d(self, data: str, format: str,
                      foreground: str = "#000000", background: str = "#FFFFFF",
                      **kwargs) -> str:
        """Generate 1D barcode SVG."""
        writer = SVGWriter()
        
        writer.set_options({
            'module_width': 0.4,
            'module_height': 15,
            'quiet_zone': 6,
            'font_size': 10,
            'text_distance': 5,
            'background': background,
            'foreground': foreground,
        })
        
        # Handle special format names
        format_map = {
            'codabar': 'codabar',
            'code93': 'code93', 
            'itf': 'itf',
        }
        barcode_format = format_map.get(format, format)
        
        try:
            # Validate and prepare data based on format
            if format == 'codabar':
                # Codabar needs start/stop characters
                if not data.startswith(('A', 'B', 'C', 'D')):
                    data = 'A' + data + 'A'
            
            code = barcode.get(barcode_format, data, writer=writer)
        except Exception as e:
            raise ValueError(f"Invalid data for {format}: {e}")
        
        buffer = io.BytesIO()
        code.write(buffer)
        return buffer.getvalue().decode('utf-8')
    
    @classmethod
    def list_formats(cls) -> dict:
        return cls.SUPPORTED_FORMATS


def generate_barcode(data: str, format: str = 'qr', 
                     filename: str = None, **kwargs) -> str:
    """Quick function to generate barcodes."""
    gen = BarcodeGenerator()
    return gen.generate(data, format, filename, **kwargs)


def main():
    parser = argparse.ArgumentParser(
        description="Industrial Barcode Generator - Multiple Formats",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
2D Formats:
  qr          QR Code - Universal, up to 4000 chars
  datamatrix  Data Matrix - Industrial, up to 2000 chars
  pdf417      PDF417 - Stacked barcode, IDs/licenses
  aztec       Aztec - Transport tickets, boarding passes

1D Formats:
  code128     Code 128 - Full ASCII, shipping/logistics
  code39      Code 39 - Alphanumeric, automotive/defense
  code93      Code 93 - Compact, logistics
  codabar     Codabar - Blood banks, libraries  
  itf         ITF - Interleaved 2 of 5, distribution
  ean13       EAN-13 - Retail products (international)
  ean8        EAN-8 - Small products
  upca        UPC-A - Retail (US/Canada)

Examples:
  python barcode_generator.py "Hello World" -f qr
  python barcode_generator.py "https://example.com" -f datamatrix
  python barcode_generator.py "Boarding Pass Data" -f aztec
  python barcode_generator.py "Driver License Info" -f pdf417
  python barcode_generator.py "ABC-123" -f code128
  python barcode_generator.py "5901234123457" -f ean13
        """
    )
    
    parser.add_argument("data", nargs='?', help="Data to encode")
    parser.add_argument("-f", "--format", default="qr", 
                        help="Barcode format (default: qr)")
    parser.add_argument("-o", "--output", help="Output SVG filename")
    parser.add_argument("-s", "--size", type=int, default=10, help="Module size")
    parser.add_argument("--fg", default="#000000", help="Foreground color")
    parser.add_argument("--bg", default="#FFFFFF", help="Background color")
    parser.add_argument("-e", "--error", default="M", choices=['L', 'M', 'Q', 'H'],
                        help="QR error correction level")
    parser.add_argument("--list", action="store_true", help="List all formats")
    
    args = parser.parse_args()
    
    if args.list:
        print("\n📊 Supported Barcode Formats:\n")
        print("2D CODES (high capacity):")
        for fmt in ['qr', 'datamatrix', 'pdf417', 'aztec']:
            print(f"  {fmt:<12} {BarcodeGenerator.SUPPORTED_FORMATS[fmt]}")
        print("\n1D CODES (linear):")
        for fmt in ['code128', 'code39', 'code93', 'codabar', 'itf', 'ean13', 'ean8', 'upca']:
            print(f"  {fmt:<12} {BarcodeGenerator.SUPPORTED_FORMATS[fmt]}")
        print()
        return
    
    if not args.data:
        parser.print_help()
        return
    
    if not args.output:
        args.output = f"barcode_{args.format}.svg"
    
    try:
        gen = BarcodeGenerator()
        gen.generate(
            data=args.data,
            format=args.format,
            filename=args.output,
            size=args.size,
            foreground=args.fg,
            background=args.bg,
            error_correction=args.error
        )
        print(f"✓ Generated: {args.output}")
        print(f"  Format: {args.format.upper()}")
        print(f"  Data: '{args.data[:50]}{'...' if len(args.data) > 50 else ''}'")
    except Exception as e:
        print(f"✗ Error: {e}")
        return 1


if __name__ == "__main__":
    main()
