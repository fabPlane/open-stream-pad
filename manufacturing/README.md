# Manufacturing files

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision. [Read the engineering notice.](../docs/status.md)

These three files go together for **Direct 02**. The board has 76 placements across 28 part numbers. The placement file is revision R3.

| File | Use |
| --- | --- |
| [Gerber_Direct02.zip](Gerber_Direct02.zip) | Copper, outline, masks, silkscreen and drills |
| [BOM_Direct02.csv](BOM_Direct02.csv) | Parts and JLCPCB catalog numbers |
| [CPL_Direct02_R3.csv](CPL_Direct02_R3.csv) | Top-side component positions and rotations |

**Hold for approval.** Require the factory to secure the OLED glass, solder all 30 flex contacts after hot assembly, solder all 14 XIAO pads and both encoder tabs, and deliver no loose parts. Confirm all eight rotation offsets against the production drawing. A quote alone cannot confirm these operations. Test one powered sample before a batch.

[Factory review sheet](../docs/assembly-review.pdf) · [Assembly instructions](../docs/assembly.md) · [First-board tests](../docs/testing.md)
