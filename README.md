# radonc-care-guides

**18 free, evidence-based supportive care guides for radiation therapy patients.**

Each guide is a standalone Python script that generates a print-ready PDF. Customize with your physician name, institution, locations, and phone number.

## Guides

### Disease Sites (13)
| Guide | Key Topics | Pages |
|-------|-----------|-------|
| Head & Neck | Mouth sores, swallowing, skin, feeding tubes, taste | ~14 |
| GI (Rectal & Anal) | Perineal skin, diarrhea, bladder, sexual health | ~19 |
| GYN | Vaginal health, brachytherapy, menopause, fertility | ~16 |
| Lung | Esophagitis, cough, pneumonitis, breathing exercises | ~13 |
| Esophageal | Swallowing, feeding tubes, pain, acid reflux | ~12 |
| Prostate | Bladder, urinary, bowel, sexual health, ADT | ~15 |
| Breast | Skin care, lymphedema, heart protection, body image | ~12 |
| Brain Metastases | Steroids, seizures, SRS vs WBRT, cognitive support | ~12 |
| Primary Brain/GBM | Temozolomide, steroids, seizures, pseudoprogression | ~12 |
| Palliative (Bone Mets) | Pain flare, spinal cord compression, retreatment | ~10 |
| Skin Cancer | Weekly skin changes, wound care, cosmetic timeline | ~10 |
| Lymphoma | Heart/thyroid screening, fertility, breast cancer risk | ~14 |
| Bladder-Sparing | Trimodal therapy, urinary symptoms, surveillance | ~13 |

### Supportive & Cross-Cutting (5)
| Guide | Key Topics | Pages |
|-------|-----------|-------|
| Immunotherapy + RT | irAEs, pneumonitis differential, steroid safety | ~12 |
| Nutrition | Calorie/protein targets, recipes by symptom, tube feeding | ~13 |
| Smoking Cessation | Why quitting matters during RT, NRT, medications | ~12 |
| Survivorship | Life after treatment, screening, exercise, emotional recovery | ~10 |
| Caregiver | Practical skills, medication tracking, self-care, crisis escalation | ~13 |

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
    "locations": ["Main Campus", "South Pavilion"],
    "phone": "555-123-4567",
    "patient_name": "John Doe"
})
```

### Config Keys

| Key | Type | Description |
|-----|------|-------------|
| `doctor_name` | `str` | Physician name on cover and contact pages |
| `institution` | `str` | Institution/department name |
| `locations` | `list[str]` | Treatment locations listed on contact page |
| `phone` | `str` | Contact phone number |
| `patient_name` | `str` | Patient name on cover (optional) |

All keys are optional. Omitted fields use sensible defaults.

## Web Interface

A free online customizer is available at [anthonyricco.com/guides](https://anthonyricco.com/guides/) — fill in your details, select guides, and download branded PDFs. No account needed.

## Evidence Base

All guides cite current clinical guidelines and landmark trials:

- NCCN Clinical Practice Guidelines, 2025 editions
- MASCC/ISOO Consensus Statements (oral mucositis, supportive care)
- ESPEN Practical Guideline: Clinical Nutrition in Cancer, 2024
- ASTRO Clinical Practice Statements
- Landmark trials: PACIFIC, ADRIATIC, KEYNOTE-689, CHALLENGE, SWOG S1826

Version 1.1 incorporated a structured peer review checking every statistical claim, dosing recommendation, and screening interval against current literature.

## Requirements

- Python 3.10+
- reportlab >= 4.0

## License

MIT — see [LICENSE](LICENSE).

## Contributing

Contributions welcome. If you spot an error, want to add a disease site, or have a better evidence citation, open an issue or pull request.

## Author

Anthony Ricco, MD — Radiation Oncologist, Main Line Health
[anthonyricco.com](https://anthonyricco.com) · [anthony@bloomhealth.care](mailto:anthony@bloomhealth.care)
