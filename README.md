# radonc-care-guides

**20 free, evidence-based patient supportive care guides.**

Each guide is a standalone Python script that generates a print-ready PDF. Customize with your physician name, institution, locations, and phone number.

Each guide includes a 4-page **My Treatment Journal** appendix so patients can track how they are feeling, note what helps, and bring questions back to the care team.

## Guides

### Disease Sites (14)
| Guide | Key Topics | Pages |
|-------|-----------|-------|
| Head & Neck | Mouth sores, swallowing, skin, feeding tubes, taste | 18 |
| GI (Rectal & Anal) | Perineal skin, diarrhea, bladder, sexual health | 21 |
| Upper GI (Pancreas / Liver / Gastric) | Antiemetics, PERT enzymes, cholangitis, RILD, ulcer safety | 14 |
| GYN | Vaginal health, brachytherapy, menopause, fertility | 21 |
| Lung | Esophagitis, cough, pneumonitis, breathing exercises | 15 |
| Esophageal | Swallowing, feeding tubes, pain, acid reflux | 17 |
| Prostate | Bladder, urinary, bowel, sexual health, ADT | 19 |
| Breast | Skin care, lymphedema, heart protection, body image | 17 |
| Brain Metastases | Steroids, seizures, SRS vs WBRT, cognitive support | 16 |
| Primary Brain/GBM | Temozolomide, steroids, seizures, pseudoprogression | 17 |
| Palliative (Bone Mets) | Pain flare, spinal cord compression, retreatment | 16 |
| Skin Cancer | Weekly skin changes, wound care, cosmetic timeline | 14 |
| Lymphoma | Heart/thyroid screening, fertility, breast cancer risk | 17 |
| Bladder-Sparing | Trimodal therapy, urinary symptoms, surveillance | 17 |

### Supportive & Cross-Cutting (6)
| Guide | Key Topics | Pages |
|-------|-----------|-------|
| Immunotherapy + RT | irAEs, pneumonitis differential, steroid safety | 18 |
| Nutrition | Calorie/protein targets, recipes by symptom, tube feeding | 18 |
| Smoking Cessation | Why quitting matters during RT, NRT, medications | 12 |
| Survivorship | Life after treatment, screening, exercise, emotional recovery | 14 |
| Caregiver | Practical skills, medication tracking, self-care, crisis escalation | 19 |
| Obesity Medicine | GLP-1 therapy, nutrition, movement, sleep, weight maintenance | 20 |

## Quick Start

```bash
pip install reportlab

# Generate a single guide
python generators/hn-guide/generate_hn_guide.py \
  --doctor "Jane Smith, MD" \
  --institution "University Cancer Center" \
  --phone "555-123-4567" \
  --patient "John Doe" \
  -o Head_Neck_Guide.pdf
```

## Programmatic Usage

```python
from generators.hn_guide.generate_hn_guide import build_guide

build_guide("output.pdf", {
    "doctor_name": "Jane Smith, MD",
    "institution": "University Cancer Center",
    "locations": "Main Campus & South Pavilion",
    "phone": "555-123-4567",
    "patient_name": "John Doe"
})
```

### Config Keys

| Key | Type | Description |
|-----|------|-------------|
| `doctor_name` | `str` | Physician name on cover and contact pages |
| `institution` | `str` | Institution/department name |
| `locations` | `str` | Treatment locations cover line |
| `phone` | `str` | Contact phone number |
| `address_1` | `str` | Location 1 address (optional) |
| `address_2` | `str` | Location 2 address (optional) |
| `patient_name` | `str` | Patient name on cover (optional) |

All keys are optional. Omitted fields use sensible defaults.

## Web Interface

A free online customizer is available at [anthonyriccomd.com/guides](https://www.anthonyriccomd.com/guides/) — fill in your details, select guides, and download branded PDFs. No account needed.

## Evidence Base

All guides cite current clinical guidelines, FDA labels, and landmark trials:

- NCCN Clinical Practice Guidelines, 2025–2026 editions
- ASTRO Clinical Practice Guidelines (including 2026 Bladder Cancer, Prostate Hypofractionation, and Pancreatic Cancer guidelines)
- MASCC/ISOO Consensus Statements (oral mucositis, supportive care)
- ESPEN Practical Guideline: Clinical Nutrition in Cancer, 2021 (and ASPEN 2026)
- Landmark trials: PACIFIC, ADRIATIC, KEYNOTE-689, CHALLENGE, EF-14

### Release history

- **1.1 (March 2026):** structured peer review checking every statistical claim, dosing recommendation, and screening interval against current literature.
- **1.2 (August 2026):** three-source review of every guide (literature sweep, OpenEvidence, model review). Patient-directed doses and rigid schedules removed where sources disagreed.
- **1.3 (November 2026):** consistency audit. Removed leftovers the August edits missed (duplicated paragraphs, contradicting old text, an editor's note printed in the Skin guide, unescaped "H&N"), fixed outdated facts, restored clinic phone lines and November 2026 FDA warnings.
- **1.4 (December 2026):** 4-model council + primary-source audit (OpenEvidence, UpToDate, Mednet, FDA/ASTRO/NCCN). Added Guide #20 (Upper GI & Hepatobiliary: Pancreas, Liver, Biliary, Gastric with ASTRO 2026 Pancreatic Cancer Guideline), explicit 911/ER/same-day Action columns across all red-flag tables, added missing 911/ED routing in Bladder and GI and Prostate contact page, standardized fever wording (`100.4°F (38.0°C) or higher`), incorporated Oct–Dec 2026 evidence (FDA dostarlimab dMMR rectal approval, ASTRO 2026 bladder, prostate & pancreatic guidelines, NCCN 2026 lymphoma regimens/surveillance, FDA Dec 17 2026 Glemway approval, CDC/ACS smoking timeline), fixed XML escaping on custom inputs, removed Helvetica-corrupting Unicode glyphs, fixed GI running headers/page numbers, and aligned/consolidated the website timeline.

Head & Neck is one major version ahead (3.4), Obesity Medicine is 2.4, Smoking Cessation is 1.5.

## Requirements

- Python 3.10+
- reportlab >= 4.0

## License

MIT — see [LICENSE](LICENSE).

## Contributing

Contributions welcome. If you spot an error, want to add a disease site, or have a better evidence citation, open an issue or pull request.

## Author

Anthony Ricco, MD — Radiation Oncologist, Main Line Health
[anthonyriccomd.com](https://www.anthonyriccomd.com) · [riccoa@mlhs.org](mailto:riccoa@mlhs.org) (Obesity Medicine guide: Bloom Health)
