"""Consumer UI against registered disposable garments and retained NLP only."""
import json
import os
from pathlib import Path
import pytest
from tests.test_attribute_cleanup import (mixed, bank, composition_boundary, category_api, language_api, palette_api, p2_api,
    attribute_api, refinement_api, expanded_api, relative_api, automatic_api, everyday_api, release, lifecycle, install, post, sports_trousers)


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_ASSISTANT_UI_BROWSER') != 'true', reason='Owned disposable browser harness')
def test_assistant_history_scores_and_profile_sliders(mixed, monkeypatch):
    from tests.test_active_minilm_registered import run_registered_browser
    from app.application.recommendation import attribute_preference_policy
    client, _, wearer, ids, _, _ = mixed
    module = install(monkeypatch); sports_trousers(client, ids)
    # The normal active UI uses ordinary preferences; do not activate P2.
    monkeypatch.setenv(attribute_preference_policy.ENVIRONMENT_KEY, 'disabled')
    attribute_preference_policy.configure('disabled')
    records = []
    for _ in range(14):
        result = post(client, wearer, 'I need black trousers.')
        assert result.status_code == 201, result.text
        records.append(result.json())
    evidence = Path(os.environ['SMART_WARDROBE_ASSISTANT_UI_EVIDENCE']); evidence.mkdir(parents=True, exist_ok=True)
    (evidence / 'FIXTURE.private.json').write_text(json.dumps({'records': records}, indent=2))
    before = [(r['id'], r['score_metadata'], r['provenance']) for r in records]
    run_registered_browser(client, wearer, module, evidence, 'attribute_cleanup_v1', browser_config='playwright.assistant-cleanup.config.ts')
    # Browser presentation cannot rewrite signed saved evidence or exact scores.
    for identifier, score, provenance in before:
        record = next(r for r in records if r['id'] == identifier)
        restored = client.get('/api/v1/chats/' + record['chat_id'], headers={'X-Wardrobe-Profile-Id': wearer})
        assert restored.status_code == 200, restored.text
        saved = restored.json()['recommendation']
        assert saved['score_metadata'] == score and saved['provenance'] == provenance
