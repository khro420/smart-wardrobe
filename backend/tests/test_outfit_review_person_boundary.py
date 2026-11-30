"""Reproduce the five-unit boundary blocker without live session/data changes."""
import copy,json
import pytest
from app.application.outfit_review import confirmation_v11 as flow,observation_v11 as visual
from app.application.outfit_review.confirmation import Correction
from app.application.outfit_review.contract import digest
from tests.test_outfit_review_v11 import modern,obs
from tests.test_outfit_review_observation import authority


def test_explicit_person_boundary_correction_preserves_items_and_strict_confirmation():
    value=modern();value['items']=value['items'][:2]
    value.update(feet_observation='uncertain',footwear_visibility='unknown')
    value['people'][0]['region']['xyxy']=[287,45,717,999]
    value['items'][0]['region']['xyxy']=[302,256,703,739]
    value['items'][1]['region']['xyxy']=[334,694,722,970]
    source=obs(value);review=flow.begin(source,authority(source));old=digest(review)
    assert flow.confirmation_issues(review)==['g2:region_outside_person']
    with pytest.raises(ValueError,match='Resolve the inventory'):
        flow.confirm(review,authority(source),old,inventory_reviewed=True)
    corrected=copy.deepcopy(value)
    corrected['people'][0]['region']['xyxy'][2]=723
    updated=flow.revise(review,authority(source),old,visual.parse_prediction(json.dumps(corrected)),
        (Correction(operation='select_target',subject='scene',reason='Owner explicitly redrew the visible person boundary.'),),selected_target='p1')
    assert flow.confirmation_issues(updated)==[]
    assert flow.current(updated).items==flow.current(review).items
    assert updated.original==review.original
    with pytest.raises(ValueError):
        flow.confirm(updated,authority(source),old,inventory_reviewed=True)
    confirmed=flow.confirm(updated,authority(source),digest(updated),inventory_reviewed=True)
    assert flow.parse_confirmation(confirmed.model_dump_json())==confirmed
