#!/usr/bin/env python3
"""
Industrial Barcode Generator - Web Interface
Supports: QR, Data Matrix, PDF417, Aztec, Code128, Code39, EAN-13, UPC-A, and more
"""

import http.server
import socketserver
import json
import traceback

from barcode_generator import BarcodeGenerator

PORT = 8080
HOST = "127.0.0.1"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Barcode Generator</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        
        :root {
            --bg-primary: #09090b;
            --bg-secondary: #18181b;
            --bg-tertiary: #27272a;
            --border: #3f3f46;
            --border-hover: #52525b;
            --text-primary: #fafafa;
            --text-secondary: #a1a1aa;
            --text-muted: #71717a;
            --accent: #3b82f6;
            --accent-hover: #2563eb;
            --accent-glow: rgba(59, 130, 246, 0.15);
            --success: #22c55e;
            --radius: 12px;
            --radius-sm: 8px;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            line-height: 1.6;
        }
        
        .app {
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        
        .header {
            padding: 1.5rem 2rem;
            border-bottom: 1px solid var(--border);
            background: var(--bg-secondary);
        }
        
        .header-content {
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        
        .logo {
            width: 40px;
            height: 40px;
            background: linear-gradient(135deg, var(--accent), #8b5cf6);
            border-radius: var(--radius-sm);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
        }
        
        .header h1 {
            font-size: 1.25rem;
            font-weight: 600;
            letter-spacing: -0.02em;
        }
        
        .header p {
            color: var(--text-muted);
            font-size: 0.875rem;
            margin-left: auto;
        }
        
        .main {
            flex: 1;
            max-width: 1400px;
            margin: 0 auto;
            width: 100%;
            padding: 2rem;
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 2rem;
        }
        
        @media (max-width: 1024px) {
            .main {
                grid-template-columns: 1fr;
            }
        }
        
        .panel {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            overflow: hidden;
        }
        
        .panel-header {
            padding: 1.25rem 1.5rem;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        
        .panel-header h2 {
            font-size: 0.9rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-secondary);
        }
        
        .panel-body {
            padding: 1.5rem;
        }
        
        .section {
            margin-bottom: 1.75rem;
        }
        
        .section:last-child {
            margin-bottom: 0;
        }
        
        .section-label {
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 0.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .section-label::after {
            content: '';
            flex: 1;
            height: 1px;
            background: var(--border);
        }
        
        textarea {
            width: 100%;
            min-height: 100px;
            padding: 1rem;
            background: var(--bg-primary);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
            color: var(--text-primary);
            font-family: 'SF Mono', 'Fira Code', monospace;
            font-size: 0.9rem;
            resize: vertical;
            transition: border-color 0.2s, box-shadow 0.2s;
        }
        
        textarea:focus {
            outline: none;
            border-color: var(--accent);
            box-shadow: 0 0 0 3px var(--accent-glow);
        }
        
        textarea::placeholder {
            color: var(--text-muted);
        }
        
        .format-tabs {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }
        
        .format-tab {
            padding: 0.5rem 1rem;
            background: transparent;
            border: 1px solid var(--border);
            border-radius: 100px;
            color: var(--text-secondary);
            font-size: 0.8rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .format-tab:hover {
            border-color: var(--border-hover);
            color: var(--text-primary);
        }
        
        .format-tab.active {
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }
        
        .format-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 0.5rem;
        }
        
        @media (max-width: 600px) {
            .format-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        
        .format-card {
            padding: 0.875rem;
            background: var(--bg-primary);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
            cursor: pointer;
            transition: all 0.2s;
            text-align: center;
        }
        
        .format-card:hover {
            border-color: var(--border-hover);
            transform: translateY(-1px);
        }
        
        .format-card.active {
            border-color: var(--accent);
            background: var(--accent-glow);
        }
        
        .format-card .name {
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 0.25rem;
        }
        
        .format-card .desc {
            font-size: 0.7rem;
            color: var(--text-muted);
        }
        
        .format-card.active .name {
            color: var(--accent);
        }
        
        .options-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
        }
        
        .option {
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }
        
        .option label {
            font-size: 0.75rem;
            font-weight: 500;
            color: var(--text-secondary);
        }
        
        .option input[type="number"] {
            padding: 0.625rem 0.75rem;
            background: var(--bg-primary);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
            color: var(--text-primary);
            font-size: 0.875rem;
            transition: border-color 0.2s;
        }
        
        .option input[type="number"]:focus {
            outline: none;
            border-color: var(--accent);
        }
        
        .color-input {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.5rem 0.75rem;
            background: var(--bg-primary);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
        }
        
        .color-input input[type="color"] {
            width: 24px;
            height: 24px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            background: transparent;
        }
        
        .color-input input[type="color"]::-webkit-color-swatch-wrapper {
            padding: 0;
        }
        
        .color-input input[type="color"]::-webkit-color-swatch {
            border-radius: 4px;
            border: 1px solid var(--border);
        }
        
        .color-input span {
            font-size: 0.8rem;
            font-family: 'SF Mono', monospace;
            color: var(--text-secondary);
        }
        
        .generate-btn {
            width: 100%;
            padding: 1rem 1.5rem;
            background: var(--accent);
            color: white;
            border: none;
            border-radius: var(--radius-sm);
            font-size: 0.9rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            margin-top: 1.5rem;
        }
        
        .generate-btn:hover {
            background: var(--accent-hover);
            transform: translateY(-1px);
            box-shadow: 0 4px 12px var(--accent-glow);
        }
        
        .generate-btn:active {
            transform: translateY(0);
        }
        
        .preview-area {
            min-height: 300px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: var(--bg-primary);
            border-radius: var(--radius-sm);
            position: relative;
        }
        
        .preview-placeholder {
            text-align: center;
            color: var(--text-muted);
        }
        
        .preview-placeholder svg {
            width: 64px;
            height: 64px;
            margin-bottom: 1rem;
            opacity: 0.3;
        }
        
        .preview-placeholder p {
            font-size: 0.9rem;
        }
        
        .barcode-display {
            padding: 2rem;
            background: white;
            border-radius: var(--radius-sm);
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .barcode-display svg {
            max-width: 100%;
            max-height: 280px;
        }
        
        .actions {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.75rem;
            margin-top: 1.5rem;
        }
        
        .action-btn {
            padding: 0.75rem 1rem;
            background: var(--bg-primary);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
            color: var(--text-secondary);
            font-size: 0.8rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
        }
        
        .action-btn:hover {
            border-color: var(--accent);
            color: var(--accent);
            background: var(--accent-glow);
        }
        
        .action-btn svg {
            width: 16px;
            height: 16px;
        }
        
        .format-info {
            margin-top: 1rem;
            padding: 0.875rem 1rem;
            background: var(--bg-tertiary);
            border-radius: var(--radius-sm);
            font-size: 0.8rem;
            color: var(--text-secondary);
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        
        .format-info-icon {
            width: 32px;
            height: 32px;
            background: var(--accent-glow);
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--accent);
            flex-shrink: 0;
        }
        
        .error-message {
            margin-top: 1rem;
            padding: 1rem;
            background: rgba(239, 68, 68, 0.1);
            border: 1px solid rgba(239, 68, 68, 0.3);
            border-radius: var(--radius-sm);
            color: #fca5a5;
            font-size: 0.85rem;
            display: none;
        }
        
        .error-message.visible {
            display: block;
        }
        
        .toast {
            position: fixed;
            bottom: 2rem;
            left: 50%;
            transform: translateX(-50%) translateY(100px);
            padding: 0.875rem 1.5rem;
            background: var(--success);
            color: white;
            border-radius: 100px;
            font-size: 0.85rem;
            font-weight: 500;
            opacity: 0;
            transition: all 0.3s ease;
            z-index: 1000;
        }
        
        .toast.visible {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
        }
        
        .sample-data {
            font-size: 0.7rem;
            color: var(--text-muted);
            margin-top: 0.5rem;
            font-style: italic;
        }
    </style>
</head>
<body>
    <div class="app">
        <header class="header">
            <div class="header-content">
                <div class="logo">📊</div>
                <h1>Barcode Generator</h1>
                <p>Industrial-grade barcode creation</p>
            </div>
        </header>
        
        <main class="main">
            <div class="panel">
                <div class="panel-header">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
                    </svg>
                    <h2>Configuration</h2>
                </div>
                <div class="panel-body">
                    <div class="section">
                        <div class="section-label">Data Input</div>
                        <textarea id="data" placeholder="Enter text, URL, or data to encode...">https://example.com</textarea>
                        <div id="sample-hint" class="sample-data">Tip: Use any text for 2D codes. 1D codes have specific requirements.</div>
                    </div>
                    
                    <div class="section">
                        <div class="section-label">Format</div>
                        <div class="format-tabs">
                            <button class="format-tab active" data-type="2d">2D Codes</button>
                            <button class="format-tab" data-type="1d">1D Codes</button>
                        </div>
                        
                        <div id="formats-2d" class="format-grid">
                            <div class="format-card active" data-format="qr">
                                <div class="name">QR Code</div>
                                <div class="desc">Universal</div>
                            </div>
                            <div class="format-card" data-format="datamatrix">
                                <div class="name">Data Matrix</div>
                                <div class="desc">Industrial</div>
                            </div>
                            <div class="format-card" data-format="pdf417">
                                <div class="name">PDF417</div>
                                <div class="desc">IDs & Docs</div>
                            </div>
                            <div class="format-card" data-format="aztec">
                                <div class="name">Aztec</div>
                                <div class="desc">Transport</div>
                            </div>
                        </div>
                        
                        <div id="formats-1d" class="format-grid" style="display: none;">
                            <div class="format-card" data-format="code128">
                                <div class="name">Code 128</div>
                                <div class="desc">Shipping</div>
                            </div>
                            <div class="format-card" data-format="code39">
                                <div class="name">Code 39</div>
                                <div class="desc">Defense</div>
                            </div>
                            <div class="format-card" data-format="ean13">
                                <div class="name">EAN-13</div>
                                <div class="desc">Retail</div>
                            </div>
                            <div class="format-card" data-format="upca">
                                <div class="name">UPC-A</div>
                                <div class="desc">US Retail</div>
                            </div>
                            <div class="format-card" data-format="ean8">
                                <div class="name">EAN-8</div>
                                <div class="desc">Small Items</div>
                            </div>
                            <div class="format-card" data-format="codabar">
                                <div class="name">Codabar</div>
                                <div class="desc">Medical</div>
                            </div>
                            <div class="format-card" data-format="itf">
                                <div class="name">ITF</div>
                                <div class="desc">Distribution</div>
                            </div>
                        </div>
                        
                        <div id="format-info" class="format-info">
                            <div class="format-info-icon">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <circle cx="12" cy="12" r="10"/>
                                    <path d="M12 16v-4M12 8h.01"/>
                                </svg>
                            </div>
                            <span>QR Code — 2D matrix, up to 4,296 characters. Best for URLs, contact info, and universal scanning.</span>
                        </div>
                    </div>
                    
                    <div class="section">
                        <div class="section-label">Options</div>
                        <div class="options-grid">
                            <div class="option">
                                <label>Module Size</label>
                                <input type="number" id="size" value="10" min="1" max="50">
                            </div>
                            <div class="option">
                                <label>Foreground</label>
                                <div class="color-input">
                                    <input type="color" id="foreground" value="#000000">
                                    <span id="fg-hex">#000000</span>
                                </div>
                            </div>
                            <div class="option">
                                <label>Background</label>
                                <div class="color-input">
                                    <input type="color" id="background" value="#FFFFFF">
                                    <span id="bg-hex">#FFFFFF</span>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <button class="generate-btn" onclick="generate()">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M5 12h14M12 5l7 7-7 7"/>
                        </svg>
                        Generate Barcode
                    </button>
                    
                    <div id="error" class="error-message"></div>
                </div>
            </div>
            
            <div class="panel">
                <div class="panel-header">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                        <circle cx="8.5" cy="8.5" r="1.5"/>
                        <polyline points="21 15 16 10 5 21"/>
                    </svg>
                    <h2>Preview</h2>
                </div>
                <div class="panel-body">
                    <div class="preview-area">
                        <div id="placeholder" class="preview-placeholder">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                                <rect x="3" y="3" width="7" height="7"/>
                                <rect x="14" y="3" width="7" height="7"/>
                                <rect x="3" y="14" width="7" height="7"/>
                                <rect x="14" y="14" width="7" height="7"/>
                            </svg>
                            <p>Configure and generate your barcode</p>
                        </div>
                        <div id="preview" class="barcode-display" style="display: none;"></div>
                    </div>
                    
                    <div id="actions" class="actions" style="display: none;">
                        <button class="action-btn" onclick="downloadSVG()">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                                <polyline points="7 10 12 15 17 10"/>
                                <line x1="12" y1="15" x2="12" y2="3"/>
                            </svg>
                            Download
                        </button>
                        <button class="action-btn" onclick="copyToClipboard()">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
                                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                            </svg>
                            Copy SVG
                        </button>
                        <button class="action-btn" onclick="openInNewTab()">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
                                <polyline points="15 3 21 3 21 9"/>
                                <line x1="10" y1="14" x2="21" y2="3"/>
                            </svg>
                            Open
                        </button>
                    </div>
                </div>
            </div>
        </main>
    </div>
    
    <div id="toast" class="toast">Copied to clipboard!</div>
    
    <script>
        const formatInfo = {
            'qr': { info: 'QR Code — 2D matrix, up to 4,296 characters. Best for URLs, contact info, and universal scanning.', sample: 'https://example.com' },
            'datamatrix': { info: 'Data Matrix — 2D matrix, up to 2,335 characters. Industrial standard for parts marking and healthcare.', sample: 'PRODUCT-12345-ABC' },
            'pdf417': { info: 'PDF417 — Stacked linear, up to 1,850 characters. Used for IDs, licenses, and shipping labels.', sample: 'Driver License Info Here' },
            'aztec': { info: 'Aztec — 2D matrix, up to 3,067 characters. Ideal for boarding passes and transport tickets.', sample: 'BOARDING-PASS-2025' },
            'code128': { info: 'Code 128 — High-density 1D barcode supporting full ASCII. Standard for shipping and logistics.', sample: 'ABC-12345' },
            'code39': { info: 'Code 39 — Alphanumeric 1D barcode (A-Z, 0-9, space, -.$/+%). Used in automotive, defense, and healthcare.', sample: 'CODE39TEST' },
            'codabar': { info: 'Codabar — Numeric 1D barcode (0-9, $:/.+-). Used in libraries, blood banks, and FedEx airbills.', sample: '12345678' },
            'itf': { info: 'ITF (Interleaved 2 of 5) — Numeric only, even digit count. Used in distribution and warehousing.', sample: '1234567890' },
            'ean13': { info: 'EAN-13 — 12 digits + check digit. International standard for retail products.', sample: '590123412345' },
            'ean8': { info: 'EAN-8 — 7 digits + check digit. Used for small packages with limited space.', sample: '9638507' },
            'upca': { info: 'UPC-A — 11 digits + check digit. Standard for retail products in North America.', sample: '01234567890' },
        };
        
        let currentFormat = 'qr';
        let currentSVG = '';
        let currentTab = '2d';
        
        // Format tabs
        document.querySelectorAll('.format-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.format-tab').forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                currentTab = tab.dataset.type;
                
                document.getElementById('formats-2d').style.display = currentTab === '2d' ? 'grid' : 'none';
                document.getElementById('formats-1d').style.display = currentTab === '1d' ? 'grid' : 'none';
                
                // Update hint
                if (currentTab === '1d') {
                    document.getElementById('sample-hint').textContent = 'Tip: 1D codes have specific data requirements. Select a format to see examples.';
                } else {
                    document.getElementById('sample-hint').textContent = 'Tip: Use any text for 2D codes. Great for URLs, text, or data.';
                }
            });
        });
        
        // Format cards
        document.querySelectorAll('.format-card').forEach(card => {
            card.addEventListener('click', () => {
                document.querySelectorAll('.format-card').forEach(c => c.classList.remove('active'));
                card.classList.add('active');
                currentFormat = card.dataset.format;
                
                const info = formatInfo[currentFormat];
                document.getElementById('format-info').querySelector('span').textContent = info ? info.info : '';
                
                // Auto-fill sample data for 1D codes
                if (info && info.sample && currentTab === '1d') {
                    document.getElementById('data').value = info.sample;
                    document.getElementById('sample-hint').textContent = `Sample: "${info.sample}"`;
                }
            });
        });
        
        // Color inputs
        document.getElementById('foreground').addEventListener('input', (e) => {
            document.getElementById('fg-hex').textContent = e.target.value.toUpperCase();
        });
        document.getElementById('background').addEventListener('input', (e) => {
            document.getElementById('bg-hex').textContent = e.target.value.toUpperCase();
        });
        
        async function generate() {
            const data = document.getElementById('data').value;
            const size = document.getElementById('size').value;
            const fg = document.getElementById('foreground').value;
            const bg = document.getElementById('background').value;
            
            const errorEl = document.getElementById('error');
            errorEl.classList.remove('visible');
            
            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        data: data,
                        format: currentFormat,
                        size: parseInt(size),
                        foreground: fg,
                        background: bg
                    })
                });
                
                const result = await response.json();
                
                if (result.error) {
                    throw new Error(result.error);
                }
                
                currentSVG = result.svg;
                document.getElementById('placeholder').style.display = 'none';
                document.getElementById('preview').style.display = 'flex';
                document.getElementById('preview').innerHTML = currentSVG;
                document.getElementById('actions').style.display = 'grid';
            } catch (e) {
                errorEl.textContent = '⚠️ ' + e.message;
                errorEl.classList.add('visible');
            }
        }
        
        function downloadSVG() {
            const blob = new Blob([currentSVG], { type: 'image/svg+xml' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `barcode_${currentFormat}.svg`;
            a.click();
            URL.revokeObjectURL(url);
        }
        
        function copyToClipboard() {
            navigator.clipboard.writeText(currentSVG).then(() => {
                showToast('Copied to clipboard!');
            });
        }
        
        function openInNewTab() {
            const blob = new Blob([currentSVG], { type: 'image/svg+xml' });
            const url = URL.createObjectURL(blob);
            window.open(url, '_blank');
        }
        
        function showToast(message) {
            const toast = document.getElementById('toast');
            toast.textContent = message;
            toast.classList.add('visible');
            setTimeout(() => toast.classList.remove('visible'), 2000);
        }
        
        // Generate on Ctrl+Enter
        document.getElementById('data').addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && e.ctrlKey) {
                generate();
            }
        });
    </script>
</body>
</html>
"""


class BarcodeHandler(http.server.SimpleHTTPRequestHandler):
    generator = BarcodeGenerator()
    
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode())
        else:
            super().do_GET()
    
    def do_POST(self):
        if self.path == '/generate':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                params = json.loads(post_data.decode())
                
                svg = self.generator.generate(
                    data=params.get('data', ''),
                    format=params.get('format', 'qr'),
                    size=params.get('size', 10),
                    foreground=params.get('foreground', '#000000'),
                    background=params.get('background', '#FFFFFF'),
                    error_correction=params.get('error_correction', 'M')
                )
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'svg': svg}).encode())
                
            except Exception as e:
                traceback.print_exc()
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        pass


def main():
    print(f"\n📊 Industrial Barcode Generator")
    print(f"   Formats: QR, Data Matrix, PDF417, Aztec, Code128, EAN, UPC, and more")
    print(f"\n🌐 Open in browser: http://{HOST}:{PORT}")
    print(f"   Press Ctrl+C to stop\n")
    
    with socketserver.TCPServer((HOST, PORT), BarcodeHandler) as httpd:
        httpd.serve_forever()


if __name__ == "__main__":
    main()
