"""Versioned source-bound shopping grammar; genuine CPU tests require opt-in."""
import os,pytest

pytestmark=pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')

@pytest.mark.parametrize('question',[
 'Is this outfit suitable for going shopping?',
 'Can I wear this outfit to go shopping?',
 'Does this outfit work for shopping?',
 "I'm going shopping.",
 "I'm going shopping with my friends.",
])
def test_both_consumers_resolve_source_bound_shopping(question):
 from app.application.nlp.cpu_resource_guard import guarded_cpu
 from app.development.mixed_wardrobe import semantic_category_shopping as assistant
 from app.application.outfit_review import review_request_v132 as reviewer
 def run():
  proposal=assistant.propose(question);assistant.checked_analysis(question,proposal)
  assert proposal['slots']['context']=='everyday.shopping'
  result=reviewer._interpret(question,'','')
  assert not result['unresolved']
  assert [r['interpretation']['context'] for r in result['occasions']]==['everyday.shopping']
 guarded_cpu(run)

@pytest.mark.parametrize('question',[
 'Is her outfit suitable for going shopping?',
 'Is this outfit unsuitable for going shopping?',
 'Is this outfit suitable for not going shopping?',
 'Buy me clothes for shopping.',
 'Buy this outfit for me.',
 'Is this outfit suitable for going shopping or to a wedding?',
 'Is this shopping bag suitable for me?',
 'My friend is going shopping.',
 'I am not going shopping.',
])
def test_uncertain_or_unowned_actions_are_not_assigned_shopping(question):
 from app.application.nlp.cpu_resource_guard import guarded_cpu
 from app.development.mixed_wardrobe import semantic_category_shopping as assistant
 from app.application.outfit_review import review_request_v132 as reviewer
 from app.domain.value_objects.attribute_conditions import AttributeRequestError
 def run():
  with pytest.raises((AttributeRequestError,ValueError)):assistant.propose(question)
  result=reviewer._interpret(question,'','')
  assert result['unresolved'] and not any(r['interpretation']['context']=='everyday.shopping' for r in result['occasions'])
 guarded_cpu(run)

def test_new_profile_keeps_historical_readers(monkeypatch):
 from app.application.outfit_review import review_dispatch,review_feedback_v15,review_feedback_v151,review_feedback_v152
 from app.application.recommendation import registered_recommendations as registered,registered_recommendations_v11,registered_recommendations_v12
 monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHOPPING)
 assert review_dispatch.resolve(review_dispatch.CATEGORY)==(review_feedback_v15.build,review_feedback_v15.VERSION)
 assert review_dispatch.resolve(review_dispatch.MULTI)==(review_feedback_v151.build,review_feedback_v151.VERSION)
 assert review_dispatch.resolve(review_dispatch.SHOPPING)==(review_feedback_v152.build,review_feedback_v152.VERSION)
 monkeypatch.setenv(registered.PRACTICAL_ENV,'true');monkeypatch.setenv(registered.SEMANTIC_ENV,'shopping_purpose_v1')
 assert registered.active() is registered_recommendations_v12
 assert registered._reader(registered_recommendations_v11.VERSION) is registered_recommendations_v11
 assert registered._reader(registered_recommendations_v12.VERSION) is registered_recommendations_v12
