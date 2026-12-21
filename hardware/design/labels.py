"""Make 14 mm adhesive Stream key legends consistent with the preview. Print at 100% on white stock."""
from pathlib import Path
import json,sys
icons=json.loads((Path(__file__).parent/'icons.json').read_text())
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="106mm" height="70mm" viewBox="0 0 106 70">']
for i,icon in enumerate(icons):
 bg='#ff6321' if i==4 else '#272c31' if i>=10 else '#f4f3f0'
 ink='#f5f5ed' if i>=10 or i==4 else '#181c20'
 art=icon.replace('currentColor',ink)
 svg.append(f'<g transform="translate({15+19*(i%5)} {15+19*(i//5)})"><circle r="7" fill="{bg}" stroke="#999" stroke-width=".1"/><g transform="scale(.35) translate(-12 -12)" fill="none" stroke="{ink}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">{art}</g></g>')
svg.append('</svg>')
(dest/'Stream-labels.svg').write_text(''.join(svg))
