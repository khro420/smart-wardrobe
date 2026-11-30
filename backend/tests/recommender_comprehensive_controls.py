"""Labelled development wardrobes; no model execution or live storage access."""
from dataclasses import replace
from tests.test_fashion_compatibility_v2 import frozen, scope
from app.development.mixed_wardrobe import core, context_selection
from app.development.mixed_wardrobe.fashion import FashionFacts


def wardrobe(size=8):
    original = frozen()
    return tuple(replace(r, snapshot=replace(r.snapshot, garment_id=f"DEV-{i:03}",
        preferred_media_id=f"DEV-media-{i:03}"))
        for i, r in enumerate(original[i % len(original)] for i in range(size)))


def diverse_wardrobe():
    """Authored controls, not photographs or genuine wearer judgments."""
    original=wardrobe()
    specs=(('Green sporty shirt',0,'green',('sporty',),'plain'),
        ('Black sporty shorts',4,'black',('sporty',),'plain'),
        ('White classic shirt',1,'white',('classic',),'plain'),
        ('Navy classic trousers',2,'navy',('classic',),'plain'),
        ('Blue casual shirt',0,'blue',('casual',),'stripe'),
        ('Blue casual trousers',3,'blue',('casual',),'plain'),
        ('Red sporty trousers',2,'red',('sporty',),'stripe'))
    return tuple(replace(original[index],snapshot=replace(original[index].snapshot,
        garment_id=f'Q-{i}',name=name,primary_colour=colour,style_tags=styles),
        declaration={**original[index].declaration,'primary_colour':colour,'style':list(styles),'pattern':pattern})
        for i,(name,index,colour,styles,pattern) in enumerate(specs))


CASES = (
    ("neutral", "Recommend an outfit.", False),
    ("black_lower", "I need black trousers.", False),
    ("exclusion", "I don't want shorts, give me trousers instead.", False),
    ("optional", "I need trousers, preferably black.", False),
    ("same_member", "I need a white plain shirt.", False),
    ("or", "I need a shirt that's either black or white.", False),
    ("missing_material", "I need a cotton shirt.", False),
    ("shopping", "I'm going shopping.", True),
    ("date", "I'm going on a date tonight.", True),
    ("library", "I'm studying at the library.", True),
)


def select(raw, contextual=False, engine="reference", independent=False, **kwargs):
    return (context_selection.select if contextual else core.select)(
        scope(), raw, "wearer", engine, independent=independent,
        _fashion=FashionFacts, **kwargs)
