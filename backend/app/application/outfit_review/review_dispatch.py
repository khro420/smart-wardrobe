"""Active reviewer selection; archived requests keep their original builder.

The process-level version override supports an owned-backend rollback without
changing private configuration, saved results or candidate source files.
"""
import os
from hashlib import sha256
from pathlib import Path

LEGACY='outfit-review-request-1.0.0'
CURRENT='outfit-review-request-1.1.0'
CANDIDATE='outfit-review-request-1.2.0'
PRACTICAL='outfit-review-request-1.2.1'
DIVERSE='outfit-review-request-1.2.2'
COLOUR='outfit-review-request-1.2.3'
PATTERN='outfit-review-request-1.2.4'
STABLE='outfit-review-request-1.2.5'
SCENARIO='outfit-review-request-1.2.6'
CONVERSATION='outfit-review-request-1.2.7'
OCCASION='outfit-review-request-1.2.8'
SHARED='outfit-review-request-1.2.9'
MANUAL='outfit-review-request-1.2.10'
CATEGORY='outfit-review-request-1.3.0'
MULTI='outfit-review-request-1.3.1'
SHOPPING='outfit-review-request-1.3.2'
INTENT='outfit-review-request-1.4.0'
CONSOLIDATED='outfit-review-request-1.5.0'
OVERRIDE='SMART_WARDROBE_REVIEWER_REQUEST_VERSION'


def selected():
    version=os.getenv(OVERRIDE,OCCASION)
    if version not in (LEGACY,CURRENT,CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):raise ValueError('Unsupported reviewer request version')
    return version


def resolve(version):
    if version==CONSOLIDATED and selected()==CONSOLIDATED:
        feedback=os.getenv('SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK','1.7.0')
        if feedback=='1.7.1':
            from .review_feedback_v171 import build,VERSION
        elif feedback=='1.7.0':
            from .review_feedback_v17 import build,VERSION
        else:raise ValueError('Unsupported consolidated Reviewer feedback version')
        return build,VERSION
    if version==LEGACY:
        from .review_feedback import build,VERSION
    elif version==CURRENT and selected() in (CURRENT,CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .request_assessment_candidate import build,VERSION
    elif version==CANDIDATE and selected() in (CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v14 import build,VERSION
    elif version==PRACTICAL and selected() in (PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v141 import build,VERSION
    elif version==DIVERSE and selected() in (DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v142 import build,VERSION
    elif version==COLOUR and selected() in (COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v143 import build,VERSION
    elif version==PATTERN and selected() in (PATTERN,STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v144 import build,VERSION
    elif version==STABLE and selected() in (STABLE,SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v145 import build,VERSION
    elif version==SCENARIO and selected() in (SCENARIO,CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v146 import build,VERSION
    elif version==CONVERSATION and selected() in (CONVERSATION,OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v147 import build,VERSION
    elif version==OCCASION and selected() in (OCCASION,SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v148 import build,VERSION
    elif version==SHARED and selected() in (SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v149 import build,VERSION
    elif version==MANUAL and selected() in (MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v1410 import build,VERSION
    elif version==CATEGORY and selected() in (CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v15 import build,VERSION
    elif version==MULTI and selected() in (MULTI,SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v151 import build,VERSION
    elif version==SHOPPING and selected() in (SHOPPING,INTENT,CONSOLIDATED):
        from .review_feedback_v152 import build,VERSION
    elif version==INTENT and selected() in (INTENT,CONSOLIDATED):
        feedback = os.getenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK', '1.6.0')
        if feedback == '1.6.2':
            from .review_feedback_v162 import build,VERSION
        elif feedback == '1.6.1':
            from .review_feedback_v161 import build,VERSION
        elif feedback == '1.6.0':
            from .review_feedback_v16 import build,VERSION
        else:
            raise ValueError('Unsupported Reviewer objective feedback version')
    else:raise ValueError('This reviewer version is unavailable; refresh the page before submitting again')
    return build,VERSION


def capabilities():
    version=selected();_,assessment=resolve(version)
    return dict(request_interpretation_version=version,request_feedback_version=assessment,
        shared_occasion_policy=shared_capabilities() if version in (SHARED,MANUAL,CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED) else None,default_request_interpretation_version=OCCASION,request_version_source='environment_override' if OVERRIDE in os.environ else 'current_default',
        historical_request_override=version!=OCCASION,occasion_category_preferences=category_capabilities() if version in (CATEGORY,MULTI,SHOPPING,INTENT,CONSOLIDATED) else None,language_resources=language_resources())


def category_capabilities():
    from app.application.recommendation import occasion_garment_preferences as policy
    policy.policy()
    return dict(version=policy.VERSION,sha256=policy.HASH,mandatory=False)


def language_resources():
    """Read-only deployment comparison. Never load, tokenize or infer a model.

    File size/presence is diagnostic, not an integrity or admission guarantee;
    normal model loading retains its full hash/version checks and RAM guard.
    """
    import importlib.metadata
    from .review_request import digest
    from app.development.mixed_wardrobe import semantic_model as model
    import json
    try:manifest=json.loads(model.MANIFEST.read_text())
    except (OSError,ValueError):return dict(metadata_matches=False,check='metadata_unavailable',full_integrity_verified=False,models_loaded=False)
    versions={}
    for package in ('spacy','en-core-web-sm','transformers'):
        try:versions[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:versions[package]=None
    missing=[]
    for name,row in manifest['files'].items():
        try:valid=(model.ASSETS/name).is_file() and (model.ASSETS/name).stat().st_size==row['bytes']
        except OSError:valid=False
        if not valid:missing.append(name)
    identity=model.identity()
    return dict(model=identity['nli_model'],revision=identity['nli_revision'],manifest_sha256=identity['assets_sha256'],
        installed_versions=versions,expected_syntax_versions={'spacy':'3.8.18','en-core-web-sm':'3.8.0'},
        missing_or_wrong_size_files=missing,metadata_matches=not missing and versions['spacy']=='3.8.18' and versions['en-core-web-sm']=='3.8.0',
        check='file_presence_size_and_package_metadata_only',full_integrity_verified=False,models_loaded=False,
        implementation_sha256=digest({name:sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in ('review_request_v127.py','review_request_v128.py','review_conversation.py','review_request_consolidated.py','review_feedback_v148.py','review_request_v129.py','review_feedback_v149.py','shared_occasion_adapter.py','review_request_v1210.py','review_feedback_v1410.py','shared_occasion_adapter_v2.py','review_request_v13.py','review_feedback_v15.py','review_reference_v2.py','review_request_v131.py','review_feedback_v151.py','review_request_v132.py','review_feedback_v152.py','shared_occasion_adapter_v3.py')}))


def shared_capabilities():
    from app.application.recommendation.shared_occasion_policy import registry,data
    from app.shared_contracts.shared_occasion_resources import HASH
    return dict(version=data()['version'],sha256=HASH,context_count=22,contexts=[dict(id=s.identifier,label=s.label) for s in registry().situations],model_role='executable_source_bound_occasion_only',feature_specific_extensions=data()['feature_specific']['reviewer'],models_loaded=False)
