import copy

import pytest

from app.domain.value_objects import request_local_source_codec as codec


def source(index):
    raw = '{"padding":"' + ('abcde' * 1000) + str(index) + '"}'
    return {'snapshot': {'garment_id': str(index)}, 'description': {'name': 'item'},
            'category_source': {'id': str(index), 'category': 'trousers',
                                'attributes_json': raw, 'additional_attributes': raw,
                                'preferred_media_id': 'media', 'updated_at': 'now'},
            'links': {}, 'media': {}, 'media_sha256': 'a' * 64}


def test_compressed_sources_round_trip_and_reject_tampering(monkeypatch):
    sources = [source(i) for i in range(10)]
    old = codec.pack_sources(sources)
    assert old['version'] == codec.VERSION
    assert codec.unpack_sources(old) == sources

    monkeypatch.setattr(codec, 'MAX_TABLE_BYTES', 12000)
    table = codec.pack_sources(sources)
    assert table['version'] == codec.COMPRESSED_VERSION
    assert codec.unpack_sources(table) == sources
    bad = copy.deepcopy(table)
    bad['blobs'][0]['sha256'] = '0' * 64
    with pytest.raises(ValueError):
        codec.unpack_sources(bad)
    bad = copy.deepcopy(table)
    bad['blobs'][0]['utf8_bytes'] = 1
    with pytest.raises(ValueError):
        codec.unpack_sources(bad)
