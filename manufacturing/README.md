# Manufacturing files

These three files go together for **Direct 02**. The board has 76 placements across 28 part numbers. The placement file is revision R3.

| File | Use |
| --- | --- |
| [Gerber_Direct02.zip](Gerber_Direct02.zip) | Copper, outline, masks, silkscreen and drills |
| [BOM_Direct02.csv](BOM_Direct02.csv) | Parts and JLCPCB catalog numbers |
| [CPL_Direct02_R3.csv](CPL_Direct02_R3.csv) | Top-side component positions and rotations |

**Require full factory assembly.** Select five boards with Standard top-side PCBA. Check for 28 matched part numbers and 76 placements per board, including DS1 (C18723026), U1 (C17209540) and R25 (C17914, UNI-ROYAL 1206W4F1300T5E). DS1 may need manual selection. Select production-file and placement confirmation, and request removal of both tooling rails.

**Hold for approval.** Require the factory to secure the OLED glass, solder all 30 flex contacts after hot assembly, solder all 14 XIAO pads and both encoder tabs, and deliver no loose parts. Confirm all eight rotation offsets against the production drawing. A quote alone cannot confirm these operations. Test one powered sample before a batch.

[Factory review sheet](../docs/assembly-review.pdf) · [Assembly instructions](../docs/assembly.md) · [First-board tests](../docs/testing.md)
