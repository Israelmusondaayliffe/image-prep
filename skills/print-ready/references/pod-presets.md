# Print-on-demand presets

Checked 2026-12-09 on each shop's own pages. Shops change these. Before relying on a number for a real order, tell the member the check date and suggest they confirm it in the shop's product page or file guidelines (that is where exact templates live). If a figure here conflicts with what the shop shows them, the shop wins.

## General rules by shop

| Shop | Formats | DPI | Max file | Colour | Transparency |
|---|---|---|---|---|---|
| Printful | JPEG, PNG, SVG (no PDF) | 300 recommended; 120-150 accepted for large items; under 600 | Pages disagree: 100 MB or 200 MB; SVG 20 MB; up to 20,000x20,000 px | sRGB IEC61966-2.1 | PNG; avoid soft fades for DTG |
| Printify | JPEG, PNG, SVG | 300 recommended; 120-150 for large items | 100 MB JPEG/PNG, 20 MB SVG | RGB (PNG RGB only) | PNG; fades to transparent print badly on DTG |
| Redbubble | JPEG, PNG only | not stated, goes by pixels | 300 MB or 13,500x13,500 px | sRGB | PNG for transparency |
| Gelato | PNG, JPEG, PDF (PDF/X-4) | 150 minimum, 300 best at final size | no maximum | sRGB for posters, canvas, apparel, mugs | PNG; 4 mm bleed on all sides |

SVG at Printful and Printify: flat art only, not photos; Printify caps SVG at 20,000 paths and ignores SVG text layers.

## Product sizes (pixels as the shop states them)

| Shop | Product | Pixels (W x H) | Print size | Note |
|---|---|---|---|---|
| Printify | Poster 12x16 | 3600 x 4800 | 12 x 16 in | 300 DPI |
| Printify | Poster 18x24 | 5400 x 7200 | 18 x 24 in | 300 DPI |
| Printify | Poster 24x36 | 7200 x 10800 | 24 x 36 in | 300 DPI |
| Printify | T-shirt front (Comfort Colors 1717) | 4500 x 5400 | 15 x 18 in | 300 DPI |
| Printify | Mug 11 oz wrap | 2700 x 1100 or 2550 x 1050 | about 9 x 3.7 in | Printify's own pages disagree; check the product page |
| Printify | Mug 15 oz wrap | 2750 x 1340 | about 9.2 x 4.5 in | 300 DPI |
| Printful | Unisex Staple tee (Bella+Canvas 3001, L-5XL) front | not stated | 15 x 18 in | 4500 x 5400 at 300 DPI |
| Redbubble | One size for every product | 7632 x 6480 | - | Redbubble's own suggestion |
| Redbubble | Poster small / medium / large | 2500x3500 / 3500x5000 / 5000x7100 | - | rows sit under no heading on the page |
| Redbubble | Art print | 3840 x 3840 | up to XL | |
| Redbubble | T-shirt (Premium, Long) | 2875 x 3900 | - | |
| Redbubble | Sticker S / M / L / XL | 600x800 / 1100x1100 / 1700x1700 / 2800x2800 | - | rows sit under no heading on the page |
| Redbubble | Mug standard / tall / travel | 2700x1120 / 2700x1624 / 2376x2024 | - | |
| Redbubble | Phone case | 1187 x 1852 | - | |
| Redbubble | Framed / canvas S / M / L | 2400x1600 / 3240x2160 / 3840x2560 | - | |
| Gelato | Poster 300x400 mm | not stated | file 308 x 408 mm (4 mm bleed) | 150-300 DPI |
| Gelato | Mug 11 oz | not stated | 200 x 96 mm printable | |

Gelato and Printful publish most pixel sizes only inside each product's file guidelines or templates. Use the print size plus DPI there.

## How to use a preset

Pass pixels when the shop gives pixels (`--width-px 5400 --height-px 7200 --dpi 300`), otherwise inches or cm plus DPI. For Gelato add 4 mm to each side for bleed (`--width-cm` and `--height-cm` include it).

## Sources

- Printful: https://support.printful.com/hc/en-us/articles/41396495537553-What-type-of-print-files-does-Printful-require , https://help.printful.com/hc/en-us/articles/50264019148177-How-should-I-prepare-my-print-file-for-the-best-results , https://www.printful.com/graphics-and-embroidery-guide , https://help.printful.com/hc/en-us/articles/18532732956828-What-should-I-know-about-the-new-standard-print-placement-for-select-DTG-products
- Printify: https://help.printify.com/hc/en-us/articles/4483617936657-What-type-of-print-files-does-Printify-require , https://printify.com/guide/design-guide/ , https://printify.com/blog/art-print-sizes/ , https://printify.com/knowledge-hub/print-areas-for-pod-products/ , https://printify.com/knowledge-hub/custom-mugs-size-guide/ , https://printify.com/knowledge-hub/dpi-for-printing/
- Redbubble: https://help.redbubble.com/hc/en-us/articles/202270679-Dimensions-Format
- Gelato: https://support.gelato.com/en/articles/8996354-what-are-the-guidelines-regarding-design-files-for-dtg-printing , https://support.gelato.com/en/articles/8996349-what-are-the-design-requirements-for-pdf-uploads , https://support.gelato.com/en/articles/8996359-what-is-the-maximum-file-size-you-can-upload , https://support.gelato.com/en/articles/8996362-what-product-formats-and-dimensions-do-you-support , https://support.gelato.com/en/articles/8996273-what-is-the-printable-area-for-mugs
