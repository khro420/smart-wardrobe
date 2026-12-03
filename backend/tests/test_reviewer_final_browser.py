"""Authenticated Chrome to disposable Reviewer, using the existing guarded CPU models."""
import os

import pytest

from tests.test_shopping_browser import mixed, bank, composition_boundary, category_api, language_api, palette_api, p2_api, attribute_api, refinement_api, expanded_api, relative_api, automatic_api, everyday_api, release, lifecycle, configure_review, image


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_REVIEWER_INTENT_BROWSER') != 'true', reason='Guarded disposable browser integration')
def test_reviewer_final_browser(mixed, monkeypatch, tmp_path):
    import httpx
    from app.application.outfit_review import review_dispatch
    from app.application.recommendation import registered_recommendations as dispatch
    from tests.test_active_minilm_registered import run_registered_browser

    client, _, wearer, _, _, _ = mixed
    client.base_url = httpx.URL('http://localhost')
    configure_review(monkeypatch, tmp_path)
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','development')
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION','monitored_desktop_v1')
    monkeypatch.setenv(review_dispatch.OVERRIDE, review_dispatch.INTENT)
    monkeypatch.setenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK', '1.6.2')
    monkeypatch.setenv(dispatch.ENV, dispatch.PROFILE)
    monkeypatch.setenv(dispatch.PRACTICAL_ENV, 'true')
    monkeypatch.setenv(dispatch.SEMANTIC_ENV, 'shopping_purpose_v1')
    (tmp_path/'CONTROL.png').write_bytes(image())
    run_registered_browser(client, wearer, dispatch.active(), tmp_path, 'shopping_purpose_v1',
                           browser_config='playwright.reviewer-final.config.ts')
