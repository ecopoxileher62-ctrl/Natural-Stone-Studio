# G2-13B — real vendor stock evidence audit

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Status: **NOT RECOVERED — no real supplier-issued stock specification found in searched Library material.**

## Required evidence

The product requirements specify that a vendor stock record must include raw block length, width and height; finished thickness; kerf; processing/trim allowance; actual usable dimensions; processing method and cutting direction; vendor identity and specification code. Values without a universal basis must be user-supplied or selected from a verified vendor template. Generic fixed stock defaults are prohibited.

## Search outcome

The Library search found general product requirements and historical development notes, but no supplier-issued specification sheet, vendor certificate, quotation, specification code or source document containing real stock dimensions and height.

No verified values can currently be recorded for:
- supplier identity or specification code;
- raw stock length/width/height;
- finished thickness;
- kerf and trim/processing allowance;
- actual usable length/width/height;
- permitted cutting directions/process.

## Fail-closed decision

Do not treat the historical 1200×600 mm 2D fit evidence as a complete vendor specification. Do not promote the historical 1170×570 mm diagnostic net to a production usable net. Do not infer stock height from 2D dimensions or finished thickness. No vendor identity, positive height, kerf, allowance, source hash or certificate is to be invented.

G1 fabrication binding must remain NOT VERIFIED until a real supplier-issued source document is provided and independently checked. This is a missing external input, not a software defect that can be fixed by selecting plausible numbers.

See the machine-readable audit JSON for the exact search scope and empty verified-evidence fields.
