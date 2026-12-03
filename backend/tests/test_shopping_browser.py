"""Optional actual Chrome/Next/authenticated review with disposable data."""
import os,pytest
from tests.test_shared_occasion_end_to_end import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,configure_review,image)

@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_BROWSER')!='true',reason='Explicit guarded browser integration')
def test_real_browser_review(mixed,monkeypatch,tmp_path):
 from tests.test_active_minilm_registered import run_registered_browser
 from app.application.recommendation import registered_recommendations as dispatch
 from app.application.outfit_review import review_dispatch
 import httpx
 client,_,wearer,_,_,_=mixed;client.base_url=httpx.URL('http://localhost')
 configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHOPPING)
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'shopping_purpose_v1')
 (tmp_path/'CONTROL.png').write_bytes(image())
 run_registered_browser(client,wearer,dispatch.active(),tmp_path,'shopping_purpose_v1',browser_config='playwright.shopping-presentation.config.ts')
