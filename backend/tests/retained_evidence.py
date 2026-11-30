"""Read-only retained locations and exact historical authority identities.

Archive certification is separate from current-source approval. These helpers
never accept new historical hashes, change numerical expectations or turn
missing evidence into a pass. Application runtime never imports this module.
"""
import os
import hashlib
import json
from pathlib import Path


def review_path(relative):
    root=Path(os.environ.get('SMART_WARDROBE_VERIFICATION_ROOT',
                             Path(__file__).resolve().parents[2]/'retained-verification')).resolve()
    target=(root/str(relative).replace('\\','/')).resolve()
    if not target.is_relative_to(root):
        raise ValueError('Retained verification reference escapes its configured root.')
    return target


def review_reference(value):
    text=str(value).replace('\\','/')
    if text.startswith('retained://'):
        return review_path(text[len('retained://'):])
    # Original external authorities stay byte-identical. Their historical
    # absolute transport references can be relocated without rewriting them.
    if len(text)>2 and text[1:3]==':/' and '/reviews/' in text:
        return review_path(text.split('/reviews/',1)[1])
    return Path(value)


def historical_authority(relative, original_sha256):
    """Read the pinned ancestor, never approve changed live authority bytes."""
    source = review_path('runtime_isolation_correction_20261109')
    manifest = (source / 'delivery-final-verified/SOURCE_MANIFEST.json').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == '7efecc48d0781af466a8f41eb9155e583b1a3676f8645f7aa90bd325682388b3', 'Original source manifest changed'
    assert json.loads(manifest)['files'].get(relative) == original_sha256, 'Wrong historical authority identity'
    target = (source / 'source' / relative).resolve()
    assert target.is_relative_to((source / 'source').resolve()), 'Historical authority escapes source root'
    value = target.read_bytes()
    assert hashlib.sha256(value).hexdigest() == original_sha256, 'Original authority bytes changed'
    return json.loads(value)


def historical_scope(kind):
    """Verify the actual B0/B1 delivery, separately from current regressions.

    These immutable scopes describe those releases, not an approval for today's
    changed tree. A passing archive check never certifies the live descendant.
    """
    records = {
        'attribute': ('phase_b1_attribute_implementation_20261104', 'c35a25321e12509afa11aebabf9bbf0605b7c93dac84c55e94aee786f23259f5'),
        'description': ('phase_b0_attribute_implementation_20261031', '25550050ae04c45ba09535a930a9940fe405b0375e6093fe0a36fd41f5b8495a'),
    }
    name, pinned = records[kind]
    root = review_path(name)
    raw = (root / 'final-source-hashes.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == pinned, 'Historical delivery manifest changed'
    sources = json.loads(raw)
    source = (root / 'source').resolve()
    for relative, expected in sources.items():
        target = (source / relative).resolve()
        assert target.is_relative_to(source), 'Historical source escapes root'
        assert hashlib.sha256(target.read_bytes()).hexdigest() == expected, ('Historical delivery bytes changed', relative)
    return source


def assert_relocated_authority(relative, current_root, original_sha256):
    """Prove a finite transport-only descendant without substituting old hashes.

    Both the exact current bytes and genuine original bytes must match their
    fixed records. Every JSON value other than a relocated review path is exact.
    Missing original evidence still fails; arbitrary observed bytes never pass.
    """
    spec = json.loads((Path(__file__).parent / 'fixtures/retained_transport_authorities.v1.json').read_text())
    assert set(spec) == {'version', 'source_manifest_sha256', 'source_review', 'files'}
    assert spec['version'] == 'retained-transport-authorities-1.0.0'
    assert spec['source_manifest_sha256'] == '7efecc48d0781af466a8f41eb9155e583b1a3676f8645f7aa90bd325682388b3'
    assert relative in spec['files'], 'Unknown relocated authority'
    entry = spec['files'][relative]
    assert set(entry) == {'original_sha256', 'relocated_sha256'}
    assert entry['original_sha256'] == original_sha256, 'Wrong original authority identity'
    current = (Path(current_root) / relative).read_bytes()
    assert hashlib.sha256(current).hexdigest() == entry['relocated_sha256'], 'Unregistered relocated authority bytes'
    review = review_path(spec['source_review'])
    manifest_bytes = (review / 'delivery-final-verified/SOURCE_MANIFEST.json').read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == spec['source_manifest_sha256'], 'Original source manifest changed'
    manifest = json.loads(manifest_bytes)
    assert manifest['files'][relative] == original_sha256
    original = (review / 'source' / relative).read_bytes()
    assert hashlib.sha256(original).hexdigest() == original_sha256, 'Original authority bytes changed'

    def relocate(value):
        if isinstance(value, dict):
            return {k: relocate(v) for k, v in value.items()}
        if isinstance(value, list):
            return [relocate(v) for v in value]
        if isinstance(value, str):
            text = value.replace('\\', '/')
            if len(text) > 2 and text[1:3] == ':/' and '/reviews/' in text:
                return 'retained://' + text.split('/reviews/', 1)[1]
        return value

    assert json.loads(current) == relocate(json.loads(original)), 'Non-transport authority change'
