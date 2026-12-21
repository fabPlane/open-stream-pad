# Direct 02 assembly review • full build

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision. [Read the engineering notice.](status.md)

Use this draft to review assembly with the manufacturer. [Placement drawing](placement.svg) · [BOM](../manufacturing/BOM_Direct02.csv) · [CPL R3](../manufacturing/CPL_Direct02_R3.csv)

Please confirm that all five 140 × 106 mm boards will be delivered depaneled, with every one of the 76 components installed and soldered. Do not ship loose components or substitute parts. Please flag any additional steps and charges before proceeding.

- **R25** must be UNI-ROYAL 1206W4F1300T5E, JLCPCB C17914, 130 Ω, 1%, 250 mW, 1206. Confirm this code in the final matched list.
- Use 1.6 mm, two-layer 1 oz green FR-4 with white silk, ENIG and tented vias. Top-side Standard PCBA. Remove both 5 mm tooling rails. All dimensions below use the top-left PCB corner as origin, looking at the component side with USB at the rear. Y increases toward the keys. CSV Y is negative.
- **DS1 C18723026.** Keep the display face up. Flat glass top left at (57.63, 6.00) mm, with the flex extending toward the keys. Bond the glass using compatible thin insulating adhesive or the vendor’s approved retention method. Keep the optical opening clear. No stress on the tail or glass. Confirm the actual lot's contact face and stack height. The lid assumes a maximum 1.70 mm glass and adhesive stack, with the 24.74 × 16.60 mm glass located within ±0.25 mm. Ensure the flex can lie flat before soldering.
- **Solder all 30 flex fingers.** Align pin 1 to X 59.85 mm, pin 30 to X 80.15 mm, all centered on Y 35.52 mm. The placement origin is the finger row. The pitch is 0.70 mm. The board provides 0.40 × 3.15 mm lands for the 0.40 × 2.00 mm fingers. There is no paste aperture on DS1. Use a factory-qualified selective solder process after hot assembly operations. No oven or wave exposure of the OLED glass. Verify continuity and adjacent joints. Confirm the soldering process and retention explicitly before release.
- **U1 C17209540.** Surface-mount the unpinned XIAO nRF52840 with all 14 edge pads soldered. Pin 1 faces upper left. USB-C projects over the rear edge. No central aperture, battery or header. Keep the unused underside contacts isolated. Confirm module revision, support, connector clearance, thermal process and seating.
- **U2 and U3** have JLCPCB placement rotations of 270°. **U4–U7, Q1 and Q2** use 180°. All eight pin-one markers should be upper left in top view. Verify all model offsets against the solder lands and return the preview for review. U6 and U7 are new.
- **D1, C18 and C19.** D1 cathode stripe goes left. The two electrolytics have positive pads on the left and negative stripes on the right. Use 6.3 × 5.4 mm parts and verify installed height below 6.2 mm. Confirm the selected parts and pad orientation before assembly.
- **SW1–SW15** have four electrical leads and two locating pegs apiece. **SW16–SW18** each have eight leads. The common anode is the lower right inner lead, with red upper left, blue upper right and green lower left. **ENC1** has five signal pins and two chassis tabs. Solder both tabs.
- Please provide the final production drawing and parts placement for approval. If full installation, retention or soldering is unavailable, hold production.

The case and caps are separate. USB firmware installation and powered functional testing are separate from the requested assembly work.
