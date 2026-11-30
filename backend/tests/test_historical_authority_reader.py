"""Archive certification never promotes a live descendant to historical authority."""
import json
from pathlib import Path
import pytest
from tests import retained_evidence as retained

REL = 'backend/tests/fixtures/context_18_activation_correction_sources.v1.json'
PIN = '6672f38daea71390d95c5e55ffcabd914910ce8c104f895b85622cd37a5efc98'


def test_real_original_is_read_without_rewriting_or_approving_live_manifest():
    before = (Path(__file__).parents[2]/REL).read_bytes()
    original = retained.historical_authority(REL, PIN)
    assert original['replacements']['backend/app/application/nlp/context_expression_matcher.py']['after'] == '02f5d4c928ff5c4b5176867469343aa2312b861c262cd698e9dd30d3c5e6a264'
    assert original != json.loads(before)
    assert (Path(__file__).parents[2]/REL).read_bytes() == before


def test_legacy_descendant_chain_cannot_consume_repinned_live_source_hashes(monkeypatch):
    from tests import integration_source_guard as guard
    original = retained.historical_authority(REL, PIN)
    read_text = Path.read_text
    def substituted(path, *args, **kwargs):
        if path.name == 'context_18_activation_correction_sources.v1.json':
            changed=json.loads(json.dumps(original))
            changed['replacements']['backend/app/application/nlp/context_expression_matcher.py']['after']='0'*64
            return json.dumps(changed)
        return read_text(path,*args,**kwargs)
    monkeypatch.setattr(Path,'read_text',substituted)
    assert guard.context_18_activation_correction_manifest()==original


@pytest.mark.parametrize('mutation',['wrong_identity','manifest','source'])
def test_historical_authority_tampering_fails_closed(tmp_path, monkeypatch, mutation):
    source = retained.review_path('runtime_isolation_correction_20261109')
    for name in ('delivery-final-verified/SOURCE_MANIFEST.json', 'source/'+REL):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((source/name).read_bytes())
    monkeypatch.setattr(retained,'review_path',lambda _:tmp_path)
    if mutation=='wrong_identity':
        with pytest.raises(AssertionError,match='Wrong historical authority identity'):retained.historical_authority(REL,'0'*64)
    else:
        name='delivery-final-verified/SOURCE_MANIFEST.json' if mutation=='manifest' else 'source/'+REL
        target=tmp_path/name;target.write_bytes(target.read_bytes()+b' ')
        with pytest.raises(AssertionError,match='Original source manifest changed' if mutation=='manifest' else 'Original authority bytes changed'):retained.historical_authority(REL,PIN)


@pytest.mark.parametrize('kind',['attribute','description'])
def test_exact_delivery_and_changed_delivery_manifest_refused(kind,tmp_path,monkeypatch):
    source=retained.historical_scope(kind)
    before=(source.parent/'final-source-hashes.json').read_bytes()
    (tmp_path/'final-source-hashes.json').write_bytes(before+b' ')
    monkeypatch.setattr(retained,'review_path',lambda _:tmp_path)
    with pytest.raises(AssertionError,match='Historical delivery manifest changed'):retained.historical_scope(kind)


@pytest.mark.parametrize('kind',['attribute','description'])
def test_delivery_source_tampering_is_not_approved_by_unchanged_manifest(kind,tmp_path,monkeypatch):
    source=retained.historical_scope(kind)
    raw=(source.parent/'final-source-hashes.json').read_bytes()
    (tmp_path/'final-source-hashes.json').write_bytes(raw)
    first=next(iter(json.loads(raw)))
    target=tmp_path/'source'/first;target.parent.mkdir(parents=True)
    target.write_bytes((source/first).read_bytes()+b' ')
    monkeypatch.setattr(retained,'review_path',lambda _:tmp_path)
    with pytest.raises(AssertionError,match='Historical delivery bytes changed'):retained.historical_scope(kind)
