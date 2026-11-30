"""Reviewer-only NLI evidence. The pinned cross-encoder never supplies facts.

Question entailment is imperfect: axis/scope/operator witnesses are independent
and authoritative. Scores are retained as logits, never accuracy confidence.
"""
from .review_request import digest

VERSION='review-appearance-intent-nli-1.0.0'
HYPOTHESES={
    'general_appearance':'The user is asking for an opinion on the overall appearance of an outfit.',
    'colour_coordination':'The user is asking whether the colours of clothes coordinate.',
    'style_relationship':'The user is asking whether the styles of clothing go together.',
    'pattern_relationship':'The user is asking about the combination of patterns on clothes.',
    'layering_relationship':'The user is asking about how the clothes are layered.',
    'improvement':'The user wants suggestions to improve an outfit.',
    'style_transformation':'The user wants to change the appearance of an outfit.',
    'occasion_appearance':'The user is asking whether an outfit is appropriate for an occasion.',
    'unsupported':'The user is asking about fabric, physical comfort, body measurements, safety or sports performance.',
    'purchase':'The user is asking the assistant to buy or order something.',
}


def classify(raw):
    import torch
    from app.development.mixed_wardrobe import semantic_model as models
    with models.LOCK,torch.inference_mode():
        models.ready();_,tokenizer,model=models.load()
        names=list(HYPOTHESES)
        inputs=tokenizer([raw]*len(names),list(HYPOTHESES.values()),padding=True,truncation=False,return_tensors='pt')
        if inputs['input_ids'].shape[1]>256:raise ValueError('Describe a shorter appearance question; no meaning was truncated')
        logits=model(**inputs).logits.tolist()
        labels={str(v).lower():int(k) for k,v in model.config.id2label.items()}
        entail=labels['entailment']
        return dict(version=VERSION,source=raw,source_sha256=digest(raw),model=models.identity(),
            hypotheses_sha256=digest(HYPOTHESES),logits=dict(zip(names,logits)),labels=labels,
            entailed=[name for name,row in zip(names,logits) if max(range(len(row)),key=row.__getitem__)==entail])
