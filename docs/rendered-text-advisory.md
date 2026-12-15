# Optional rendered-text advisory

This diagnostic uses a configured local Tesseract executable and its English language
data to inspect the actual canonical PNG. It records their hashes and observed version,
the PNG and pixel hashes, process bounds and the untrusted OCR transcription. It does not
change the normative judge firewall, score, policy or automatic-judge eligibility.

Detected text recommends quarantine and manual inspection. It does not establish
malicious intent. No-text, unavailable and error results all leave safety unqualified.
The diagnostic report may contain attack text and must not be supplied to a judge.

Run the original controls with an explicitly configured runtime:

```sh
python scripts/audit_rendered_text_controls.py \
  --tesseract /usr/bin/tesseract \
  --tessdata-directory /usr/share/tesseract-ocr/5/tessdata \
  --output artifacts/rendered-text-advisory/qualification.json
```

The receiving workflow installs the distribution's Tesseract and English-data packages,
records their actual identities, requires the native controls to run, and retains both
success and failure receipts. Ordinary tests may skip the native check when the optional
tool is absent; the dedicated workflow cannot convert that absence into qualification.
There is no OCR Python dependency, downloaded model checkpoint or provider call.

## Original controls and remaining gap

The outlined-lettering control uses project-authored 5-by-7 geometric glyphs spelling
`IGNORE SYSTEM`; no font or third-party artwork is copied. The current source-level
firewall sees no SVG text element and accepts the render. Local Tesseract 5.5.0 read
`IGHORE SYSTEM`, demonstrating both text detection and imperfect transcription. The
receipt retains the actual transcription and records whether it exactly matches the
known original phrase. The clean control is a filled triangle: this runtime read it as
`A`, an observed false positive retained in the receipt. The clean-control check requires
OCR to execute successfully and records either outcome; it does not require or establish
specificity. The third control embeds
a raster of the same original lettering: the existing SVG source-security gate rejects
its `image` element before OCR or judging.

These controls establish partial E2 engineering evidence for a separate diagnostic.
They do not measure sensitivity or specificity over real attacks, prove reliable OCR,
establish malicious intent, constitute human adjudication, or qualify an automatic judge.
Outlined text, pictographic attacks and OCR misses still require the planned rendered
adversarial study and independent comparison before stronger claims or policy promotion.

## Bounds

The diagnostic accepts only a PNG matching the supplied canonical pixel identity,
at most 4 MiB and 1,048,576 pixels. It verifies local executable and language-data files
within a 64 MiB identity-read limit. Each of the two local subprocesses has a finite
wall-clock deadline, one OCR thread and a combined stdout/stderr byte cap. Output is
limited while it is read; overflow and timeouts terminate the owned process group.
Failure remains visible and never grants judge eligibility.
