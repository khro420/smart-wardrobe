"""Signed disposable registered persistence with retained NLP, no model load."""
import json
import uuid

import pytest
from app.domain.value_objects import request_local_source_codec as codec
from app.application.recommendation import registered_recommendations as dispatch
from tests.test_recommender_quality import (
    mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,
    attribute_api,refinement_api,expanded_api,relative_api,automatic_api,
    everyday_api,release,lifecycle,post)
from tests.test_shared_occasion_policy import install


@pytest.mark.parametrize('compressed',[False,True])
def test_signed_selection_history_replay_and_profile_rollback(mixed,monkeypatch,compressed):
    client,old,wearer,ids,_,_=mixed
    install(monkeypatch)
    module=dispatch.active()
    with module.RegisteredStore().connection() as con:
        captured=module.RegisteredStore().capture(con,old.catalog['owner_id'],wearer)
    original_size=len(codec.encode(captured['original']['source_table']))
    if compressed:
        monkeypatch.setattr(codec,'MAX_TABLE_BYTES',original_size-1)
    key=uuid.uuid4().hex
    result=post(client,wearer,'I need black trousers.',key)
    assert result.status_code==201,result.text
    value=result.json()
    with module.RegisteredStore().connection() as con:
        row=con.execute('select proof_json from recommendation_selection_proofs where id=?',(value['id'],)).fetchone()
        proof=json.loads(row[0])
    table=proof['catalog']['original']['source_table']
    assert table['version']==(codec.COMPRESSED_VERSION if compressed else codec.VERSION)
    assert post(client,wearer,'I need black trousers.',key).json()['id']==value['id']
    # Change the default profile, retaining the original signed record's reader.
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'stable_source_v1')
    history=client.get('/api/v1/chats/'+value['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer})
    assert history.status_code==200,history.text
    restored=history.json()['recommendation']
    assert restored['read_only'] and restored['score_metadata']==value['score_metadata']
    assert restored['provenance']==value['provenance']


def test_pre_consolidated_resources_remain_exact_authority():
    from pathlib import Path
    from copy import deepcopy
    from app.application.recommendation.registered_archive_resources import accepts_resources
    path=Path(__file__).parents[1]/'app/application/recommendation/config/registered_pre_consolidated_resources.v1.json'
    for version,resources in json.loads(path.read_text())['resources'].items():
        assert accepts_resources(resources,{},version)
        changed=deepcopy(resources);changed['forged_source']='not authorised'
        assert not accepts_resources(changed,{},version)
