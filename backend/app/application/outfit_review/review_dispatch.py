"""Active reviewer selection; archived requests keep their original builder.

The process-level version override supports an owned-backend rollback without
changing private configuration, saved results or candidate source files.
"""
import os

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
OVERRIDE='SMART_WARDROBE_REVIEWER_REQUEST_VERSION'


def selected():
    version=os.getenv(OVERRIDE,CURRENT)
    if version not in (LEGACY,CURRENT,CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):raise ValueError('Unsupported reviewer request version')
    return version


def resolve(version):
    if version==LEGACY:
        from .review_feedback import build,VERSION
    elif version==CURRENT and selected() in (CURRENT,CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .request_assessment_candidate import build,VERSION
    elif version==CANDIDATE and selected() in (CANDIDATE,PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v14 import build,VERSION
    elif version==PRACTICAL and selected() in (PRACTICAL,DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v141 import build,VERSION
    elif version==DIVERSE and selected() in (DIVERSE,COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v142 import build,VERSION
    elif version==COLOUR and selected() in (COLOUR,PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v143 import build,VERSION
    elif version==PATTERN and selected() in (PATTERN,STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v144 import build,VERSION
    elif version==STABLE and selected() in (STABLE,SCENARIO,CONVERSATION):
        from .review_feedback_v145 import build,VERSION
    elif version==SCENARIO and selected() in (SCENARIO,CONVERSATION):
        from .review_feedback_v146 import build,VERSION
    elif version==CONVERSATION and selected()==CONVERSATION:
        from .review_feedback_v147 import build,VERSION
    else:raise ValueError('This reviewer version is unavailable; refresh the page before submitting again')
    return build,VERSION


def capabilities():
    version=selected();_,assessment=resolve(version)
    return dict(request_interpretation_version=version,request_feedback_version=assessment)
