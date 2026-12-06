"""Actual codec limits; synthetic byte controls, never model/user evidence."""
import base64
import copy
import hashlib
import random
import tracemalloc
import zlib

import pytest

from app.domain.value_objects import request_local_source_codec as c


def source(index, text='x'):
    return dict(snapshot={'garment_id': str(index)}, description={'name': 'item'},
                category_source=dict(id=str(index), category='trousers',
                    attributes_json=text, additional_attributes=None,
                    preferred_media_id='media', updated_at='now'),
                links={}, media={}, media_sha256='a'*64)


def sized_source(index, size):
    row=source(index, '')
    row['category_source']['attributes_json']='x'*(size-len(c.encode(row)))
    assert len(c.encode(row))==size
    return row


def compressed():
    rows=[source(i, str(i)+'x'*100000) for i in range(40)]
    table=c.pack_sources(rows)
    assert table['version']==c.COMPRESSED_VERSION
    return rows, table


def test_actual_3mib_reader_boundary_and_writer_switch():
    rows=[source(i, str(i)+'x'*78000) for i in range(40)]
    table=c.pack_sources(rows)
    assert table['version']==c.VERSION
    # Fill one existing leaf to the exact physical budget. Digest/length fields
    # are recalculated; no unknown extension field is admitted to reach it.
    blob=table['blobs'][-1]
    for _ in range(5):
        gap=c.MAX_TABLE_BYTES-len(c.encode(table))
        if gap==0:break
        blob['text'] += 'y'*gap
        blob['utf8_bytes']=len(blob['text'].encode())
        blob['sha256']=hashlib.sha256(blob['text'].encode()).hexdigest()
    assert len(c.encode(table))==3145728
    restored=c.unpack_sources(table)
    assert c.pack_sources(restored)==table
    blob['text']+='y';blob['utf8_bytes']+=1
    blob['sha256']=hashlib.sha256(blob['text'].encode()).hexdigest()
    with pytest.raises(ValueError,match='Oversized codec source table'):
        c.unpack_sources(table)
    restored[-1]['category_source']['attributes_json']+='y'
    assert c.pack_sources(restored)['version']==c.COMPRESSED_VERSION


def test_actual_source_and_count_and_expansion_boundaries():
    exact=sized_source(0,262144)
    assert c.unpack_sources(c.pack_sources([exact]))==[exact]
    too_big=copy.deepcopy(exact);too_big['category_source']['attributes_json']+='x'
    with pytest.raises(ValueError,match='Expanded codec source'):
        c.pack_sources([too_big])
    rows=[sized_source(i,262144) for i in range(100)]
    assert sum(len(c.encode(r)) for r in rows)==26214400
    assert c.unpack_sources(c.pack_sources(rows))==rows
    with pytest.raises(ValueError,match='source count'):
        c.pack_sources(rows+[source(100)])
    with pytest.raises(ValueError,match='source count'):
        c.pack_sources([])


def test_high_entropy_evidence_still_refuses_physical_overflow():
    rng=random.Random(61206)
    # Base64 nearly consumes compression's benefit again in its JSON envelope.
    rows=[source(i,base64.b64encode(rng.randbytes(140000)).decode()) for i in range(24)]
    with pytest.raises(ValueError,match='byte budget'):
        c.pack_sources(rows)


@pytest.mark.parametrize('mutation',['base64','truncated','trailing','multiple','hash','short','long','bomb','nondict'])
def test_compressed_bad_leaf_refuses(mutation):
    _,table=compressed();blob=table['blobs'][0]
    raw=base64.b64decode(blob['zlib_base64'])
    if mutation=='base64':blob['zlib_base64']='not base64!'
    elif mutation=='truncated':blob['zlib_base64']=base64.b64encode(raw[:-1]).decode()
    elif mutation=='trailing':blob['zlib_base64']=base64.b64encode(raw+b'trailing').decode()
    elif mutation=='multiple':blob['zlib_base64']=base64.b64encode(raw+zlib.compress(b'next')).decode()
    elif mutation=='hash':blob['sha256']='0'*64
    elif mutation=='short':blob['utf8_bytes']=1
    elif mutation=='long':blob['utf8_bytes']+=1
    elif mutation=='bomb':blob['zlib_base64']=base64.b64encode(zlib.compress(b'x'*(4*1024*1024))).decode();blob['utf8_bytes']=10
    else:table['blobs'][0]=None
    with pytest.raises(ValueError):c.unpack_sources(table)


@pytest.mark.parametrize('mutation',['invalid','boolean','duplicate','unused','version'])
def test_reference_and_inventory_integrity(mutation):
    _,table=compressed()
    if mutation=='invalid':table['entries'][0]['description']={'blob':999}
    elif mutation=='boolean':table['entries'][0]['description']={'blob':True}
    elif mutation=='duplicate':table['blobs'].append(copy.deepcopy(table['blobs'][0]))
    elif mutation=='unused':
        raw=b'unused';table['blobs'].append(dict(sha256=hashlib.sha256(raw).hexdigest(),utf8_bytes=len(raw),zlib_base64=base64.b64encode(zlib.compress(raw)).decode()))
    else:table['version']='unregistered'
    with pytest.raises(ValueError):c.unpack_sources(table)


def test_declared_aggregate_refused_before_excessive_inflation():
    _,table=compressed()
    table['blobs']=[dict(sha256='0'*64,utf8_bytes=262144,zlib_base64='') for _ in range(101)]
    # Unique leaves make the aggregate guard independently observable.
    for i,b in enumerate(table['blobs']):
        raw=(str(i).encode()+b'x'*262144)[:262144]
        b['zlib_base64']=base64.b64encode(zlib.compress(raw)).decode()
        b['sha256']=hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError,match='leaf expansion'):
        c.unpack_sources(table)


def test_typical_compressed_roundtrip_has_bounded_python_peak():
    rows,table=compressed()
    tracemalloc.start()
    try:
        assert c.unpack_sources(table)==rows
        _,peak=tracemalloc.get_traced_memory()
    finally:tracemalloc.stop()
    # A measured bound for this 4 MB authored workload, not an inference floor
    # or a claim about total process RAM on arbitrary 100-source data.
    assert peak<64*1024*1024
