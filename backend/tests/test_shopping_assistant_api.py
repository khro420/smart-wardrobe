"""Genuine Assistant integration using only the disposable fixture wardrobe."""
import os,pytest
from tests.test_shared_occasion_end_to_end import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post)

@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')
@pytest.mark.parametrize('raw',["I'm going shopping.","I'm going shopping with my friends."])
def test_genuine_assistant_shopping(mixed,monkeypatch,raw):
 from app.application.recommendation import registered_recommendations as dispatch
 import httpx
 client,_,wearer,_,_,_=mixed;client.base_url=httpx.URL('http://localhost')
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'shopping_purpose_v1')
 response=post(client,wearer,raw);assert response.status_code==201,response.text
 result=response.json();p=result['provenance']['registered_wardrobe_selection']['semantic_proposal']
 assert p['slots']['context']=='everyday.shopping'
 assert result['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
