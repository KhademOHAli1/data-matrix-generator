# Barcode Generator

A Python-based industrial barcode generator with SVG export and web interface.

## Features

### 2D Codes (High Capacity)
- **QR Code** — Universal, up to 4,296 characters
- **Data Matrix** — Industrial standard, up to 2,335 characters  
- **PDF417** — Stacked barcode for IDs, licenses, shipping
- **Aztec** — Transport tickets, boarding passes

### 1D Codes (Linear)
- **Code 128** — Full ASCII, shipping and logistics
- **Code 39** — Alphanumeric, automotive and defense
- **EAN-13 / EAN-8** — International retail products
- **UPC-A** — North American retail
- **ITF** — Interleaved 2 of 5, distribution
- **Codabar** — Libraries, blood banks, FedEx

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/barcode-generator.git
cd barcode-generator

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Web Interface

```bash
python app.py
```

Open http://127.0.0.1:8080 in your browser.

### Command Line

```bash
# QR Code
python barcode_generator.py "https://example.com" -f qr -o output.svg

# Data Matrix
python barcode_generator.py "PRODUCT-12345" -f datamatrix -o output.svg

# PDF417
python barcode_generator.py "License Data" -f pdf417 -o output.svg

# Aztec
python barcode_generator.py "Boarding Pass" -f aztec -o output.svg

# Code 128
python barcode_generator.py "ABC-12345" -f code128 -o output.svg

# EAN-13 (12 digits)
python barcode_generator.py "590123412345" -f ean13 -o output.svg

# List all formats
python barcode_generator.py --list
```

### Python API

```python
from barcode_generator import BarcodeGenerator

gen = BarcodeGenerator()

# Generate QR Code
svg = gen.generate("https://example.com", format="qr")

# Generate with options
svg = gen.generate(
    data="Hello World",
    format="qr",
    size=10,
    foreground="#000000",
    background="#FFFFFF",
    error_correction="H"
)

# Save to file
gen.generate("Data", format="datamatrix", filename="output.svg")
```

## Options

| Option | Description | Default |
|--------|-------------|---------|
| `size` | Module size in pixels | 10 |
| `foreground` | Foreground color (hex) | #000000 |
| `background` | Background color (hex) | #FFFFFF |
| `error_correction` | QR error level (L/M/Q/H) | M |

## Format Requirements

| Format | Data Requirements |
|--------|-------------------|
| QR Code | Any text up to ~4000 chars |
| Data Matrix | Any text up to ~2000 chars |
| PDF417 | Any text up to ~1800 chars |
| Aztec | Any text up to ~3000 chars |
| Code 128 | Full ASCII |
| Code 39 | A-Z, 0-9, space, -.$/+% |
| EAN-13 | 12 digits (check digit auto-calculated) |
| EAN-8 | 7 digits (check digit auto-calculated) |
| UPC-A | 11 digits (check digit auto-calculated) |
| ITF | Even number of digits |
| Codabar | 0-9, $:/.+- |

## Dependencies

- `qrcode` — QR Code generation
- `python-barcode` — 1D barcode generation
- `pdf417gen` — PDF417 generation
- `Pillow` — Image processing

## License

MIT License - see [LICENSE](LICENSE) file.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-format`)
3. Commit your changes (`git commit -am 'Add new format'`)
4. Push to the branch (`git push origin feature/new-format`)
5. Open a Pull Request
