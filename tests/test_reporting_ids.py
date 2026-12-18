"""Check the reporting models against the skills' invented examples."""

import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from models.alignment import ObservationAlignment
from models.observation_enrichment import ObservationEnrichment


class ReportingIdTests(unittest.TestCase):
    def test_registry_ids_in_reporting_models(self):
        skills = Path(__file__).resolve().parents[1] / ".agents" / "skills"
        for model, example, collection in (
            (ObservationAlignment, "match-observations-cra-database/references/example_alignment.json", "observations"),
            (ObservationEnrichment, "enrich-observations/references/example_enrichment.json", "experiments"),
        ):
            with self.subTest(model=model.__name__):
                data = json.loads((skills / example).read_text(encoding="utf-8"))
                row = data[collection][0]
                current = row["observation_id"]
                legacy = current.removeprefix(f"{data['reference_number']}_")
                self.assertNotEqual(current, legacy)
                for identifier in (current, legacy):
                    row["observation_id"] = identifier
                    doc = model.model_validate_json(json.dumps(data))
                    self.assertEqual(getattr(doc, collection)[0].observation_id, identifier)

                row["observation_id"] = f"{data['reference_number'] + 1}_{legacy}"
                with self.assertRaisesRegex(ValidationError, "Reference conflict"):
                    model.model_validate_json(json.dumps(data))
