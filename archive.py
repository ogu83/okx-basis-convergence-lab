import json
import hashlib
from pathlib import Path

import numpy as np
from collections import Counter

HOUR = 3_600_000
WALL = 1_685_577_600_000  # 2023-06-01 00:00:00 UTC
SNAPSHOT = Path(__file__).resolve().parent.parent / 'okx-pump-detector-lab/data/snapshots/stage-0-dev-v2'

MANIFEST_SHA256 = 'b350b8929f450ed974efe49881f05a548d133fb1aeac81fc5b81cff3c9637300'
SLOT = 8 * HOUR
MONTHS = [f'{y:04d}-{m:02d}' for y in range(2022, 2024) for m in range(1, 13)][2:17]

_FILES = [
    'roster.parquet',
    'spot_pair.parquet',
    'funding.parquet',
] + [f'spot_candles/month={m}/part.parquet' for m in MONTHS] + [f'swap_candles/month={m}/part.parquet' for m in MONTHS]


def check_times(stamps):
    stamps = np.asarray(stamps)
    if np.any(~np.isfinite(stamps)):
        raise ValueError('non-finite timestamp')
    if np.any(stamps >= WALL):
        raise ValueError('timestamp at or beyond wall')


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def verify(root=SNAPSHOT):
    root = Path(root)
    manifest_path = root / 'manifest.json'
    if digest(manifest_path) != MANIFEST_SHA256:
        raise ValueError('manifest hash mismatch')
    files = json.loads(manifest_path.read_text())['files']
    for rel in _FILES:
        if files[rel]['sha256'] != digest(root / rel):
            raise ValueError(f'file hash mismatch: {rel}')


def identities(roster, funding):
    result = {}
    counts = Counter(name.partition('#OLD#')[0] for name in roster.inst_id)
    for row in roster.itertuples(index=False):
        name = row.inst_id
        if name in funding:
            result[name] = name
            continue
        plain = name.partition('#OLD#')[0]
        if plain not in funding or counts[plain] != 1:
            continue
        stamps = funding[plain][0]
        if (stamps.size and row.first_open_time <= stamps.min()
                and stamps.max() <= row.last_open_time + 60000):
            result[name] = plain
    return result
