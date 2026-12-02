import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('03_DESTINATION', '04_CATALOG', '05B-07_RESEARCH_MANIFEST', '05C_ROUTE', 'Q1-Q5_FINDINGS')


def load(name):
    schema = json.loads((ROOT / 'SCHEMAS' / f'{name}.schema.json').read_text(encoding='utf-8'))
    fixture = json.loads((ROOT / 'FIXTURES' / f'{name}.json').read_text(encoding='utf-8'))
    return Draft202012Validator(schema, format_checker=FormatChecker()), fixture


class SchemaTests(unittest.TestCase):
    def test_schemas_and_fixtures(self):
        for name in NAMES:
            with self.subTest(name=name):
                validator, fixture = load(name)
                validator.check_schema(validator.schema)
                validator.validate(fixture)

    def test_both_site_modes(self):
        v, x = load('03_DESTINATION')
        x['site_mode'] = 'ongoing_guide'
        x['trip_days'] = None
        v.validate(x)
        x['site_mode'] = 'focused_trip'
        self.assertFalse(v.is_valid(x))

    def test_adult_policy(self):
        v, x = load('03_DESTINATION')
        x['adult_content'] = 'public_unfolded'
        self.assertFalse(v.is_valid(x))

    def test_private_field_rejected(self):
        v, x = load('03_DESTINATION')
        x['booking_reference'] = 'synthetic'
        self.assertFalse(v.is_valid(x))

    def test_location_range(self):
        v, x = load('04_CATALOG')
        x['entries'][0]['location']['lat'] = 91
        self.assertFalse(v.is_valid(x))

    def test_place_requires_location_and_source(self):
        v, x = load('04_CATALOG')
        x['entries'][0]['location'] = None
        self.assertFalse(v.is_valid(x))
        x['entries'][0]['kind'] = 'topic'
        v.validate(x)

    def test_traversal(self):
        v, x = load('04_CATALOG')
        for path in ('../Test.md', '01-Destination/../Test.md', '/01-Destination/Test.md', '01-Destination/Test.md/extra'):
            with self.subTest(path=path):
                x['entries'][0]['path'] = path
                self.assertFalse(v.is_valid(x))

    def test_species_exception_requires_group_and_reason(self):
        v, x = load('04_CATALOG')
        e = x['entries'][0]
        e.update(kind='species', exceptional_species=True)
        self.assertFalse(v.is_valid(x))
        e.update(species_group='birds', exception_reason='Synthetic rationale')
        v.validate(x)

    def test_stub_cannot_be_eligible(self):
        v, x = load('04_CATALOG')
        x['entries'][0].update(implementation_status='stub', publication_status='eligible')
        self.assertFalse(v.is_valid(x))

    def test_partial_manifest_without_block(self):
        v, x = load('05B-07_RESEARCH_MANIFEST')
        v.validate(x)
        x['results'][0]['has_block'] = False
        self.assertFalse(v.is_valid(x))

    def test_r3_no_human_approval_required(self):
        v, x = load('05C_ROUTE')
        v.validate(x)
        x['maturity'] = 'R4'
        self.assertFalse(v.is_valid(x))
        x['human_approval'] = 'Synthetic approval'
        v.validate(x)

    def test_route_publication_gate(self):
        v, x = load('05C_ROUTE')
        for changes in ({'maturity':'R2'}, {'independent_qa':'pending'}, {'material_blockers':['closed gate']}):
            with self.subTest(changes=changes):
                y = {**x, **changes}
                self.assertFalse(v.is_valid(y))
                y['publication_status'] = 'draft'
                v.validate(y)

    def test_r1_unmeasured_draft(self):
        v, x = load('05C_ROUTE')
        x.update(maturity='R1', publication_status='draft', legs=[], walking_total_m=0, walking_total_s=0)
        v.validate(x)
        x['maturity'] = 'R2'
        self.assertFalse(v.is_valid(x))

    def test_verified_finding_requires_evidence_of_resolution(self):
        v, x = load('Q1-Q5_FINDINGS')
        f = dict(finding_id='F1', entry_id='PLACE-0001', base_commit='0'*40, gate='Q4', severity='major', evidence='Synthetic', expected='x', observed='y', status='verified', resolution=None, verified_at=None)
        x['findings'].append(f)
        self.assertFalse(v.is_valid(x))
        f.update(resolution='Synthetic correction verified', verified_at='2026-12-02T00:00:00Z')
        v.validate(x)

if __name__ == '__main__':
    unittest.main()
