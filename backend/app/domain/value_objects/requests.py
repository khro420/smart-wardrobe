from typing import Literal
from pydantic import BaseModel, Field, StrictBool, field_validator, model_validator, ConfigDict


class ConstructionFeatures(BaseModel):
    model_config = ConfigDict(extra='forbid')
    collared_neckline: StrictBool | None
    tailored_cut: StrictBool | None
    structured_shape: StrictBool | None


class AppearanceReview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    withdraw: StrictBool = False
    construction_features: ConstructionFeatures | None = None
    condition_observation: Literal['clean_intact', 'needs_attention', 'unknown'] | None = None

    @model_validator(mode='after')
    def complete_action(self):
        if self.withdraw:
            if self.construction_features is not None or self.condition_observation is not None:
                raise ValueError('Withdrawal cannot include new observations.')
        elif self.construction_features is None or self.condition_observation is None:
            raise ValueError('Review the construction facts and dated condition observation.')
        return self


class ContextualSuitabilityReview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    review_style: StrictBool | None = None
    wedding_choice: Literal['unknown', 'allow', 'deny'] | None = None
    appearance_review: AppearanceReview | None = None

    @model_validator(mode='after')
    def requires_action(self):
        if self.appearance_review is not None and (self.review_style is not None or self.wedding_choice is not None):
            raise ValueError('Save appearance observations separately from style or wedding actions.')
        if self.review_style is None and self.wedding_choice is None and self.appearance_review is None:
            raise ValueError('Choose a review or override action.')
        return self


class GarmentAppearanceUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    appearance_review: AppearanceReview


class GarmentWeddingUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    wedding_choice: Literal['unknown', 'allow', 'deny']


class OwnerStyleConfirmation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    contract: Literal['owner-style-confirmation-1.0.0']
    expected_revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    style: str = Field(min_length=1, max_length=100)


class OwnerColourFamily(BaseModel):
    model_config=ConfigDict(extra='forbid')
    contract: Literal['owner-colour-family-1.0.0']
    expected_revision: str = Field(pattern=r'^[0-9a-f]{64}$')
    family: Literal['black','white','grey','navy','blue','red','green','yellow','orange','pink','purple','brown','beige','cream'] | None


class DescriptionOperation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['set', 'clear', 'empty', 'unsure']
    value: object = None

    @model_validator(mode='after')
    def exact_operation(self):
        if ('value' in self.model_fields_set) != (self.kind == 'set'):
            raise ValueError('Only set operations must contain a value.')
        return self


class DescriptionUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    contract: Literal['garment-description-update-1.0.0']
    expected_revision: str = Field(strict=True, pattern=r'^[0-9a-f]{64}$')
    operations: dict[str, DescriptionOperation] = Field(min_length=1, max_length=14)

    @model_validator(mode='after')
    def bounded_description(self):
        from app.domain.value_objects.garment_description_evidence import FIELDS, encode
        if not set(self.operations) <= set(FIELDS):
            raise ValueError('Unknown description field.')
        if len(encode(self.model_dump(exclude_unset=True))) > 32768:
            raise ValueError('Description update exceeds encoding limit.')
        return self


class SubtypeUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    action_id: str
    expected_revision: str | None
    state: Literal['Known','Unspecified','Inapplicable']
    value: str | None
    review_basis: Literal['owner_review','synthetic_fixture_declaration']
    reason: str = Field(min_length=1,max_length=500)


class ReviewItem(BaseModel):
    colour_family_confirmation: OwnerColourFamily | None = None
    subtype_update: SubtypeUpdate | None = None
    description_update: DescriptionUpdate | None = None
    style_confirmation: OwnerStyleConfirmation | None = None
    item_id: str
    decision: Literal["accepted", "rejected"]
    name: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    primary_colour: str | None = Field(default=None, max_length=50)
    pattern: str | None = Field(default=None, max_length=50)
    attributes: dict[str, object] = Field(default_factory=dict)
    preferred_media: Literal["crop", "vtoff", "mirror"] | None = None

    @field_validator("name", "category", "primary_colour", "pattern")
    @classmethod
    def trim_review_text(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Review values must not be blank.")
        return value

    @field_validator("attributes")
    @classmethod
    def manual_attributes_only(cls, value):
        for key, item in value.items():
            if key not in {"fit", "style", "material", "custom_tags", "color_temperature", "is_dominant"}:
                raise ValueError("Only reviewable garment attributes may be edited here.")
            if key == "color_temperature":
                if item not in {"warm", "cool", "neutral"}:
                    raise ValueError("Colour temperature must be warm, cool or neutral.")
                continue
            if key == "is_dominant":
                if not isinstance(item, bool):
                    raise ValueError("Colour dominance must be true or false.")
                continue
            values = item if isinstance(item, list) else [item]
            if len(values) > 20 or any(v is not None and (not isinstance(v, str) or len(v) > 100) for v in values):
                raise ValueError("Use at most 20 text values of up to 100 characters per attribute.")
        return value


class ReviewRequest(BaseModel):
    items: list[ReviewItem] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_items(self):
        if len({item.item_id for item in self.items}) != len(self.items):
            raise ValueError("Review each candidate only once per request.")
        from app.domain.value_objects.garment_description_evidence import encode
        actions = [item.description_update.model_dump(exclude_unset=True) for item in self.items if item.description_update is not None]
        if actions and len(encode(actions)) > 262144:
            raise ValueError('Typed review batch exceeds encoding limit.')
        return self


class ConfirmRequest(BaseModel):
    admission_mode: Literal['manual_review_v1', 'automatic_structural_v1'] = 'manual_review_v1'
    save_mode: Literal["garments", "outfit"]
    item_ids: list[str] = Field(min_length=1, max_length=100)
    outfit_name: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def valid_selection(self):
        if len(set(self.item_ids)) != len(self.item_ids):
            raise ValueError("Select each candidate only once.")
        if self.outfit_name is not None:
            self.outfit_name = self.outfit_name.strip()
        if self.save_mode == "outfit" and not self.outfit_name:
            raise ValueError("An outfit name is required.")
        if self.admission_mode == 'automatic_structural_v1' and self.save_mode != 'garments':
            raise ValueError('Automatic finalisation saves garments only.')
        return self


class GarmentUpdate(BaseModel):
    appearance_update: GarmentAppearanceUpdate | None = None
    wedding_update: GarmentWeddingUpdate | None = None
    colour_family_confirmation: OwnerColourFamily | None = None
    subtype_update: SubtypeUpdate | None = None
    description_update: DescriptionUpdate | None = None
    style_confirmation: OwnerStyleConfirmation | None = None
    name: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    primary_colour: str | None = Field(default=None, max_length=50)
    pattern: str | None = Field(default=None, max_length=50)
    is_favourite: bool | None = None
    attributes: dict[str, object] | None = None

    @field_validator("attributes")
    @classmethod
    def validate_manual_attributes(cls, value):
        return ReviewItem.manual_attributes_only(value) if value is not None else None

    @field_validator("name", "category", "primary_colour", "pattern")
    @classmethod
    def validate_text(cls, value):
        return ReviewItem.trim_review_text(value)


class OutfitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    garment_ids: list[str] = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Outfit name must not be blank.")
        return value

    @field_validator("description")
    @classmethod
    def trim_description(cls, value):
        return value.strip() if value is not None else None

    @field_validator("garment_ids")
    @classmethod
    def unique_garments(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Select each garment only once.")
        return value


class OutfitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_favourite: bool | None = None
    garment_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Outfit name must not be blank.")
        return value

    @field_validator("description")
    @classmethod
    def trim_description(cls, value):
        return value.strip() if value is not None else None

    @field_validator("garment_ids")
    @classmethod
    def unique_garments(cls, value):
        if value is not None and len(set(value)) != len(value):
            raise ValueError("Select each garment only once.")
        return value


class VisualisationCreate(BaseModel):
    person_image_id: str
    outfit_id: str | None = None
    recommendation_id: str | None = None

    @model_validator(mode="after")
    def has_exactly_one_source(self) -> "VisualisationCreate":
        if bool(self.outfit_id) == bool(self.recommendation_id):
            raise ValueError("Provide exactly one of outfit_id or recommendation_id.")
        return self


class VisualisationPrepare(BaseModel):
    outfit_id: str | None = None
    recommendation_id: str | None = None

    @model_validator(mode="after")
    def has_exactly_one_source(self) -> "VisualisationPrepare":
        if bool(self.outfit_id) == bool(self.recommendation_id):
            raise ValueError("Provide exactly one of outfit_id or recommendation_id.")
        return self


class RecommendationCreate(BaseModel):
    request_text: str = Field(min_length=1, max_length=500)


class RecommendationSaveAsOutfit(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)


class PreferenceUpsert(BaseModel):
    preference_value: dict[str, object] = Field(default_factory=dict)
    weight: float | None = Field(default=None, ge=0, le=1)

    @field_validator("weight", mode="before")
    @classmethod
    def numeric_weight(cls, value):
        if isinstance(value, bool):
            raise ValueError("Weight must be a number from 0 to 1.")
        return value
