# Value 07 manufacturing files

Use these three files together as one set. They are not interchangeable with files from Direct 02 or Direct 03. Factory review and powered tests come before a batch. See the [project status](../docs/status.md).

| Exact input | Purpose |
|---|---|
| [Gerber_Value07.zip](Gerber_Value07.zip) | Two-layer board, masks, stencil, outline and drills |
| [BOM_Value07.csv](BOM_Value07.csv) | 17 part numbers |
| [CPL_Value07.csv](CPL_Value07.csv) | 57 top positions with the library rotation adjustments |

Check with `shasum -a 256 -c SHA256SUMS` from this folder. Keep the negative Y coordinates in the CPL. U2 and U3 use 270°, U4 and U12 use 180° and the other parts use 0°. Verify actual pin 1 rather than applying another rotation.

## Settings

Standard assembly, top side, FR-4, two layers, 140 × 106 × 1.6 mm, 1 oz copper, OSP finish, tented vias. Rails extend the panel to 140 × 116 mm. Keep the production file and parts placement reviews on and automatic confirmation off.

## Five-board estimate

About **$200**, or **$203** with rail removal. That is close to **$41 per assembled board** before freight, tax, case, programming and tests. This is an estimate, not a JLCPCB quote. Most prices come from a JLCPCB quote for the previous private revision on 22 December 2026. The display module, its header and one resistor use catalog prices. [Breakdown](../docs/costs.csv) · [Parts](../docs/parts.csv)

## The display

J1 is a four-pin header and DS1 is the display module that sits on it. Both lines list the same position on purpose. Ask the factory to confirm the order of the two solder steps and the price before approving. Use the [assembly drawing](../docs/assembly-review.pdf).

**To solder the display yourself,** leave DS1 and J1 out of the factory order and follow the [build guide](../docs/assembly.md#solder-the-display-yourself).
