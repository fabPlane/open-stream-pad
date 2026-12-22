# Direct 03 manufacturing files

Use these three files together as one Direct 03 set. The dial footprint was corrected after Direct 02, so files from the two revisions are not interchangeable even if the resistor matches. Factory review and powered tests come before a batch. See the [project status](../docs/status.md).

| Exact input | Purpose |
|---|---|
| [Gerber_Direct03.zip](Gerber_Direct03.zip) | Board, masks, stencil, outline and route-mode plated and non-plated drills |
| [BOM_Direct03.csv](BOM_Direct03.csv) | 30 part numbers including R25 C17914, 130 Ω, 1%, 1206, 0.25 W |
| [CPL_Direct03_R4.csv](CPL_Direct03_R4.csv) | 97 top positions with the library rotation adjustments |

Check with `shasum -a 256 -c SHA256SUMS` from this folder. Use these files as a set. The unadjusted Fabdesk position export lacks the placement rotations. Keep the negative Y coordinates in the CPL. U2 and U3 use 270°, U4 through U12 use 180° and the other parts use 0°. Verify actual pin 1 rather than applying another rotation.

## Five-board estimate

JLCPCB, 22 December 2026 Bangkok time. Standard four-layer FR-4, 140 × 106 × 1.6 mm, 1 oz outer and 0.5 oz inner copper, green mask, white silkscreen, ENIG, plugged vias. Standard top assembly of five. Rails and fiducials extend the panel to 140 × 116 mm. Keep production file and parts placement review enabled and automatic confirmation off.

| Line | USD |
|---|---:|
| PCB | 54.65 |
| Assembly including components | 247.71 |
| Displayed subtotal | 302.36 |
| Separate rail removal | 3.31 |
| **Estimate with removal** | **305.67** |

About **$61.13 per PCBA** before freight, tax, further review charges, enclosure, flashing or functional tests. See the [breakdown](../docs/costs.csv) and [30 line items](../docs/parts.csv). At review, all 30 lines had sufficient catalog quantities for 485 placements plus 203 allowance units. No stock is reserved.

The [component check](../hardware/checks/catalog-check.csv) lists the catalog package, rating or function and document fingerprint for every row. It uses 24 files from JLCPCB and six manufacturer PDFs from TI. Fourteen are family datasheets. Match the exact order number and rating in the parts list before accepting a replacement.

**Check the quantity next to DS1.** The quote initially matched all 30 lines while pricing zero displays. The reviewed total includes five C18723026 displays after manual selection, five C17209540 controllers and five C470748 encoders.

## Fully soldered delivery

The USD 9.98 manual line is consistent with 605 joints at USD 0.0165 each. Per board, that would cover 60 Omron leads, 24 RGB leads, seven encoder joints and 30 OLED contacts. That arithmetic cannot confirm how the factory will process each part. The special fee of USD 4.95 names the display. [JLCPCB lists manual OLED flex soldering separately](https://jlcpcb.com/help/article/jlcpcb-supported-personalized-services) at USD 0.05 per contact. If charged in addition, 150 contacts would add USD 7.50. Do not count it twice.

Review the [factory drawing and flex pin map](../docs/assembly-review.pdf) and [placement offsets](../hardware/checks/placement-check.csv). Require every joint, glass retention and rail removal with no loose parts. The eight underside contacts on the XIAO are intentionally isolated. All 14 castellated contacts have top paste. DS1 has 30 solder-mask openings and zero paste apertures. The soldering method and physical hold-down still require approval. [Full checklist](../docs/status.md).

## Screen alignment

Use the solder row as the placement reference. Pin 1 is on the left when USB is at the top. The nominal glass is 24.70 × 16.60 mm. Its upper left is at X 57.65, Y 6.00 mm measured down from the PCB top left. The Fabdesk fabrication outline and render include an extra 0.02 mm per side. Do not center the glass on the component placement point.

Page 3 of the factory drawing maps all 30 contacts. The [projected fit check](../hardware/checks/flex-fit.txt) compares the actual Gerber lands, mask openings and the nominal tail with dimensional and placement variations. The model assumes straight, evenly spaced contacts. Only joint inspection and electrical testing can establish connection quality.
