"""Fresh draws avoid only the previous full combination; never weaken gates."""
from collections import Counter
from itertools import product
from unittest.mock import Mock
from types import SimpleNamespace
import pytest
from app.application.recommendation.reservoir_selector import ReservoirSelector,IncompleteSelection
from tests.test_homepage_recommendation import candidates,session,service
from tests.test_recommendation_persistence import store,connect


def test_nonrepeat_reservoir_is_uniform_over_remaining_complete_stream():
    rows=candidates();counts=Counter()
    for draws in product(range(2),range(3)):
        sequence=iter(draws)
        result=ReservoirSelector(lambda n:next(sequence)).select(session(rows),avoid_key=rows[1].key)
        assert result.count==4 and result.candidate!=rows[1]
        counts[result.candidate.key]+=1
    assert set(counts.values())=={2} and len(counts)==3


def test_single_eligible_combination_repeats_without_becoming_no_result():
    rows=candidates()[:1]
    result=ReservoirSelector(Mock(side_effect=AssertionError('No draw needed'))).select(session(rows),avoid_key=rows[0].key)
    assert result.candidate==rows[0] and result.count==1


def test_changed_wardrobe_previous_key_has_no_effect():
    rows=candidates()
    normal=ReservoirSelector(lambda n:0).select(session(rows))
    changed=ReservoirSelector(lambda n:0).select(session(rows),avoid_key=(('one_piece','missing'),))
    assert changed==normal


def test_avoiding_previous_cannot_accept_incomplete_stream():
    row=candidates()[0]
    class Broken:
        result=SimpleNamespace(complete=False,candidate_count=1,status='Running')
        def __iter__(self):yield row
        def close(self):pass
    with pytest.raises(IncompleteSelection):ReservoirSelector().select(Broken(),avoid_key=row.key)


def test_real_homepage_new_keys_do_not_repeat_and_same_key_is_idempotent(store):
    path,repo,_=store
    with connect(path) as c:
        c.execute("INSERT INTO processing_items(id,job_id,detected_category,confidence,crop_media_id,preferred_media_id,attributes_json,review_status,created_at) VALUES('second-item','job','vest_dress',1,'media','media','{}','confirmed','now')")
        c.execute("INSERT INTO garments(id,user_id,processing_item_id,preferred_media_id,name,category,attributes_json,created_at,updated_at) VALUES('second','owner','second-item','media','Second dress','vest_dress','{}','now','now')")
    home=service(store,ReservoirSelector(lambda n:0));ids=[];keys=[]
    for i in range(5):
        value=home.recommend('owner',f'visit-{i}');assert value['status']=='Selected'
        ids.append(value['recommendation']['id']);keys.append(tuple(x['garment_id'] for x in value['recommendation']['items']))
        replay=home.recommend('owner',f'visit-{i}')
        assert replay['replayed'] and replay['recommendation']['id']==ids[-1]
    assert len(set(ids))==5 and all(a!=b for a,b in zip(keys,keys[1:]))
    assert repo.latest_homepage_key('other') is None
    assert repo.latest_homepage_key('owner','unrelated-wearer') is None
    with connect(path) as c:assert c.execute('SELECT count(*) FROM nlp_chats').fetchone()[0]==0
