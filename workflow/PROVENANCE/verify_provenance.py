"""Render the recovery inventory from hashes taken from readable original bytes."""
import json
from pathlib import Path
import re

CANDIDATES = {
    'my_jerusalem_integrated_poc.zip': 'OSRM parser and profile sampling adapted',
    'my_jerusalem_walking_route_measurement.zip': 'Inspected standalone companion',
    'my_jerusalem_walking_route_tool.zip': 'Inspected earlier routing variant',
    'my_jerusalem_elevation.zip': 'Inspected standalone companion',
    'audit_internal_links.py': 'Markdown parser adapted',
    'MY_JERUSALEM_TASK-13_WORK.zip': 'Historical audit data only',
}


def inventory(receipt):
    records = []
    for name, use in CANDIDATES.items():
        digest = receipt['artifacts'].get(name)
        if digest is not None and not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError(f'invalid SHA256 for {name}')
        records.append(dict(file=name, sha256=digest,
                            availability='RECOVERED' if digest else 'SOURCE_NOT_RECOVERED',
                            use=use if digest else 'None'))
    return records


if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    print(json.dumps(inventory(json.loads((root / 'legacy-sha256.json').read_text())), indent=2))
