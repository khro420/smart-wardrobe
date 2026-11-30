"""An unsupported occasion must finish before any feedback inference."""
from app.application.outfit_review.service import ReviewService
from tests.test_outfit_review_prototype import observer,analyzed


def test_occasion_refusal_retains_confirmation_and_never_invokes_judge():
    calls=[]
    def refuse(text):
        calls.append(text)
        raise ValueError('semantic_unaccounted_meaning')
    def forbidden_judge(*args):
        raise AssertionError('Feedback inference must not start for refused occasion')
    service=ReviewService(observer,refuse,judge=forbidden_judge,cleanup=False)
    try:
        view=analyzed(service);id=view['id'];revision=view['revision']
        service.confirm(id,'alice',revision,True)
        confirmation=service.entries[id].confirmation
        service.evaluate(id,'alice',revision,"I'm wearing this outfit to play volleyball.",True,True).result(3)
        after=service.view(id,'alice')
        assert after['state']=='failed' and after['confirmed'] and after['result'] is None
        assert after['error']['code']=='OccasionClarification'
        assert after['revision']==revision and service.entries[id].confirmation is confirmation
        assert calls==["I'm wearing this outfit to play volleyball."] and not service.busy
    finally:
        service.close()
