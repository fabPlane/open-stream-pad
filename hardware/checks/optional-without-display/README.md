# Optional quote for local OLED attachment

Use only if JLCPCB declines the display operation and a qualified local assembler will attach it. This alternative changes who installs the OLED. The finished device still requires DS1.

For a 75-part factory build, use the [same Direct 02 copper and drills](../../../manufacturing/Gerber_Direct02.zip) with **both CSVs in this folder**. The only omitted reference is DS1. Do not mix these CSVs with the full 76-part set. Leave the 30 lands clean, free of paste and unpopulated. Complete all hot operations and remove the rails before shipment.

Source one Wisevision X096-2864KSWPG01-H30, C18723026, per board separately. Have a qualified assembler verify the contact side and footprint against the actual panel, bond it and join all 30 fingers per the [assembly drawing](../../../docs/placement.svg) and [flex instructions](../../../docs/assembly.md). Inspect wetting and alignment under magnification, verify continuity and check for unintended bridges against the schematic. Several adjacent fingers intentionally share nets. Keep the assembly unpowered until inspection is complete. Follow the [first-board test](../../../docs/testing.md).
