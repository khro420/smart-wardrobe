"""Source-bound whole-clause objectives over the existing Reviewer parser."""
import re
from hashlib import sha256
from pathlib import Path
from collections import defaultdict
from copy import deepcopy

from . import review_conversation, review_request_v132 as previous, review_source
from .review_request import digest

VERSION = 'outfit-review-request-1.4.0'
STYLE = r'(smart[ -]casual|vintage|streetwear|casual|sporty|formal|classic|minimal)'
COLOUR = r'(?:my |the |these )?colou?rs?'
RULES = (
    ('appearance', None, rf"(?:i (?:want|would like) to (?:look|dress) |does (?:this|my) outfit look ){STYLE}"),
    ('appearance', None, rf"(?:i(?:'m| am) aiming for |i would like |i want )(?:a |an )?(?:more )?{STYLE} (?:look|appearance|style)"),
    ('appearance', None, rf"i want to dress in (?:a |an )?{STYLE} style"),
    ('appearance', 'negative', rf"i (?:don't|do not) want to look {STYLE}"),
    ('dress_code', None, rf"(?:the dress code is |the event requires ){STYLE}(?: clothing)?"),
    ('dress_code', 'casual', r'i was told to dress casually'),
    ('requirements_state', 'unknown', r"(?:i (?:don't|do not) know (?:the dress code|whether .+ (?:is|are) allowed)|i(?:'m| am) unsure what clothing is required)"),
    ('requirements_state', 'conflicting', r'i (?:received|have) conflicting clothing instructions'),
    ('requirements_state', 'none_known', r'(?:i know of no clothing requirements|no known (?:clothing requirements|dress code))'),
    ('palette_goal', 'coordination', rf'(?:do {COLOUR} (?:match|go well together|coordinate)|(?:is the colou?r combination|are (?:the |my )?colou?rs) coordinated)'),
    ('palette_goal', 'intentional_contrast', rf"(?:i want {COLOUR} to contrast|i(?:'m| am) aiming for contrasting colou?rs|does this outfit achieve intentional colou?r contrast)"),
    ('style_goal', 'continuity', r'(?:do (?:these|my) clothes match in style|is the styling consistent|do these garments share a similar style)'),
    ('style_goal', 'intentional_contrast', r"(?:i want contrasting styles|i(?:'m| am) intentionally mixing different styles|does this outfit achieve a deliberate style contrast)"),
)


def objective(text):
    phrase = ' '.join(text.casefold().replace('’', "'").strip(' .?!,').split())
    for axis, default, pattern in RULES:
        match = re.fullmatch(pattern, phrase)
        if match:
            value = default or match.group(1).replace('-', '_').replace(' ', '_')
            if value == 'negative':
                return 'excluded_appearance', match.group(1).replace(' ', '_')
            return axis, value
    if re.fullmatch(r'the dress code is [a-z -]+', phrase):
        return 'dress_code', 'unsupported'
    return None


def plan(raw, tokens, field):
    left, right = review_source.bounds(tokens)
    binding = objective(raw[left:right])
    if binding and (field == 'goal' or binding[0] in ('dress_code', 'requirements_state')):
        return dict(speech_act='annotation', review_objective=dict(axis=binding[0], value=binding[1]))
    return review_conversation.plan(raw, tokens, field)


class ObjectiveDocument:
    """Expose additional independent sentence boundaries to the existing assembler."""

    def __init__(self, document):
        self.document = document

    def __getattr__(self, name):
        return getattr(self.document, name)

    def __iter__(self):
        return iter(self.document)

    def __getitem__(self, index):
        return self.document[index]

    @property
    def sents(self):
        for sentence in self.document.sents:
            # Preserve quoted, conditional and alternative scopes as a unit.
            if any(t.is_quote or t.lower_ in ('if', 'unless', 'except', 'or') for t in sentence):
                yield sentence
                continue
            start = sentence.start
            for token in sentence:
                if token.text != ',' or token.i == start:
                    continue
                following = token.i + 1
                if following < sentence.end and self.document[following].lower_ in ('and', 'but'):
                    following += 1
                if following == sentence.end:
                    continue
                end = next((t.i for t in self.document[following:sentence.end] if t.text == ','), sentence.end)
                left = self.document[start:token.i]
                right = self.document[following:end]
                following_subject = any(t.dep_ in ('nsubj', 'nsubjpass') for t in right)
                if objective(right.text) or (objective(left.text) and following_subject):
                    yield left
                    start = following
            yield self.document[start:sentence.end]


def _interpret(goal, occasion, requirements, **controls):
    from .review_request import parse

    parser = controls.pop('parser', parse)

    def parsed(raw):
        return ObjectiveDocument(parser(raw)) if raw == goal else parser(raw)

    value = previous._interpret(goal, occasion, requirements, conversation=plan, parser=parsed, **controls)
    objectives = []
    by_axis = defaultdict(set)
    for component in value['components']:
        binding = component.get('meaning', {}).get('review_objective')
        if binding:
            objectives.append(dict(**binding, source=component['source'], origin='review_request_text'))
            by_axis[binding['axis']].add(binding['value'])
    for row in objectives:
        axis, direction = row['axis'], row['value']
        reason = None
        if len(by_axis[axis]) > 1:
            reason = 'Different directions were given for the same goal. Which should I assess?'
        elif axis == 'excluded_appearance':
            reason = 'You want to avoid that look. Which appearance would you like instead?'
        elif axis == 'requirements_state' and direction != 'none_known':
            reason = 'Which clothing instructions actually apply?'
        elif axis == 'dress_code' and direction not in ('casual', 'smart_casual', 'formal'):
            reason = 'Which clothing details are required? This dress code is outside the supported appearance rules.'
        elif axis == 'dress_code' and 'none_known' in by_axis['requirements_state']:
            reason = 'You mentioned a dress code and also said there were no known requirements. Which applies?'
        row['status'] = 'clarify' if reason else 'understood'
        if reason:
            value['unresolved'].append(dict(kind=axis, source=row['source'], reason=reason))
        else:
            kind = {'appearance':'desired_appearance', 'palette_goal':'colour_coordination',
                    'style_goal':'style_relationship'}.get(axis, axis)
            value['intents'].append(dict(kind=kind, source=row['source'], covered=True))
    value.update(version=VERSION, intent_policy_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), review_objectives=objectives, fully_interpreted=not value['unresolved'])
    value['identity_sha256'] = digest({k:v for k,v in value.items() if k != 'identity_sha256'})
    return validate(value, value['sources'])


def validate(value, sources):
    if value['version'] != VERSION or value['identity_sha256'] != digest({k:v for k,v in value.items() if k != 'identity_sha256'}):
        raise ValueError('Reviewer objective identity changed')
    if value['intent_policy_sha256'] != sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError('Reviewer objective implementation changed')
    for row in value['review_objectives']:
        s = row['source']
        if objective(sources[s['field']][s['start']:s['end']]) != (row['axis'], row['value']):
            raise ValueError('Reviewer objective source changed')
    old = deepcopy(value)
    old['version'] = previous.VERSION
    old['identity_sha256'] = digest({k:v for k,v in old.items() if k != 'identity_sha256'})
    previous.validate(old, sources)
    return value


def interpret(goal, occasion, requirements, **controls):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda: _interpret(goal, occasion, requirements, **controls))
