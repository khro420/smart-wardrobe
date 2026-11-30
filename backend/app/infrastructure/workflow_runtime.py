from app.infrastructure.ai.mirrored_garment_reconstruction import reconstruct_mirrored_garment_png
"""Concrete bindings used only by the FastAPI composition root."""
from app.application.ports.workflow_runtime import WorkflowRuntime, configure_workflow
from app.infrastructure.ai.garment_segmentation_adapter import get_garment_adapter
from app.infrastructure.ai.attribute_embedding_adapter import get_attribute_adapter
from app.infrastructure.ai.vtoff_adapter import get_standardisation_adapter
from app.infrastructure.media import protected_media_store
from app.infrastructure.persistence import postgresql_repository
from app.application.wardrobe.wardrobe_service import WardrobeWriter
from app.application.ports.visualisation_repository import (
    VisualisationRuntime,
    configure_visualisation,
)
from app.domain.value_objects.visualisation_plan import VTONConfiguration
from app.infrastructure.ai.gpu_runtime import gpu_inference_slot
from app.infrastructure.ai.vton_adapter import get_vton_adapter
from app.infrastructure.ai.vton_preprocessing import validate_generated_output
from app.infrastructure.config import (
    VTON_GUIDANCE_SCALE, VTON_HEIGHT, VTON_INFERENCE_STEPS,
    VTON_QUEUE_LIMIT, VTON_SEED, VTON_WIDTH,
)


class LocalWorkflowRepository:
    connection = staticmethod(postgresql_repository.connection)
    utcnow = staticmethod(postgresql_repository.utcnow)


class ProtectedMediaAdapter:
    path_for_owner = staticmethod(protected_media_store.media_path_for_owner)
    store_bytes = staticmethod(protected_media_store.store_media_bytes)
    store_image = staticmethod(protected_media_store.store_image)


def configure_local_workflow():
    import os
    from app.application.wardrobe.wearer_category_service import configure as configure_categories, ENVIRONMENT_KEY as CATEGORY_KEY
    category_policy=configure_categories(os.getenv(CATEGORY_KEY,'disabled'))
    from app.application.wardrobe.description_policy import select_policy, ENVIRONMENT_KEY as DESCRIPTION_KEY
    description_policy = select_policy(os.getenv(DESCRIPTION_KEY, 'disabled'))
    from app.application.recommendation.attribute_execution_selection import AttributeExecutionSelection,ENVIRONMENT_KEY as ATTRIBUTE_KEY
    attributes=AttributeExecutionSelection(os.getenv(ATTRIBUTE_KEY,'disabled'))
    language_profile=os.getenv('SMART_WARDROBE_ASSISTANT_LANGUAGE_PROFILE','disabled')
    if language_profile not in ('disabled','conversational_language_v1') or language_profile!='disabled' and not attributes.enabled:
        raise ValueError('Invalid conversational language profile/dependencies.')
    if attributes.enabled and os.getenv('SMART_WARDROBE_ASSISTANT_ENABLED','false').lower()!='true':
        raise ValueError('Attribute requests require the integrated Assistant.')
    from app.application.recommendation.assistant_execution_selection import AssistantExecutionSelection, ENVIRONMENT_KEY as EXECUTION_KEY, DEFAULT_ENGINE
    from app.application.recommendation.assistant_scoring_selection import AssistantScoringSelection, ENVIRONMENT_KEY as SCORING_KEY, DEFERRED
    # Reject invalid server settings at startup, including disabled integration.
    execution = AssistantExecutionSelection(os.getenv(EXECUTION_KEY,DEFAULT_ENGINE))
    scoring = AssistantScoringSelection(os.getenv(SCORING_KEY,DEFERRED))
    from app.application.recommendation.registered_recommendations import enabled as registered_enabled
    if registered_enabled() and not (os.getenv('SMART_WARDROBE_ASSISTANT_ENABLED','false').lower()=='true' and attributes.enabled and description_policy is not None and category_policy is not None and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE')=='context_18_v1'):
        raise ValueError('Registered wardrobe ranking requires Assistant, qualified descriptions, wearer policy, attributes and context18.')
    from app.application.recommendation.local_preference_assistant import ENVIRONMENT_KEY as LOCAL_KEY,PROFILE as LOCAL_PROFILE
    local_profile=os.getenv(LOCAL_KEY,'disabled')
    if local_profile not in ('disabled',LOCAL_PROFILE):raise ValueError('Unknown local preference profile.')
    if local_profile!='disabled' and not (os.getenv('SMART_WARDROBE_ASSISTANT_ENABLED','false').lower()=='true' and attributes.enabled and description_policy is not None and category_policy is not None and language_profile=='conversational_language_v1' and scoring.profile=='experimental_compatibility_decision_v1'):
        raise ValueError('Local preferences require Assistant, B0/B1, conversational language, wearer policy and P1/C1 decision scoring.')
    from app.application.nlp.normalized_request_v1 import ENVIRONMENT_KEY as NORMAL_KEY,PROFILE as NORMAL_PROFILE
    normalization_profile=os.getenv(NORMAL_KEY,'disabled')
    if normalization_profile not in ('disabled',NORMAL_PROFILE):raise ValueError('Unknown normalization profile.')
    if normalization_profile!='disabled' and (local_profile!=LOCAL_PROFILE or os.getenv('SMART_WARDROBE_VERIFIED_SUBTYPE_PROFILE','disabled')!='disabled' or os.getenv(CATEGORY_KEY)!='gender_category_v1'):
        raise ValueError('Normalized v1 requires the explicit v1 wearer/B0/B1/local preference dependency bundle.')
    from app.application.nlp.compositional_request_v1 import ENVIRONMENT_KEY as COMPOSE_KEY,PROFILE as COMPOSE_PROFILE
    composition_profile=os.getenv(COMPOSE_KEY,'disabled')
    if composition_profile not in ('disabled',COMPOSE_PROFILE):raise ValueError('Unknown compositional input profile.')
    if composition_profile!='disabled' and (normalization_profile!='disabled' or local_profile!=LOCAL_PROFILE or os.getenv('SMART_WARDROBE_VERIFIED_SUBTYPE_PROFILE','disabled')!='disabled' or os.getenv(CATEGORY_KEY)!='gender_category_v1'):
        raise ValueError('Composition requires the explicit v1 wearer/B0/B1/local dependency bundle and disabled 1.8 opt-in.')
    from app.application.recommendation.attribute_preference_policy import configure as configure_preferences, ENVIRONMENT_KEY as PREFERENCE_KEY
    from app.application.recommendation.assistant_scoring_selection import DECISION
    preference_policy=configure_preferences(os.getenv(PREFERENCE_KEY,'disabled'),dependencies=(
        attributes.enabled and description_policy is not None and scoring.profile==DECISION
        and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE')=='context_18_v1'
        and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_PROFILE')=='general_context_v1'
        and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_RANKING_PROFILE')=='context_relevance_decision_v1'))
    from app.application.recommendation.palette_compatibility_policy import configure as configure_palette,ENVIRONMENT_KEY as PALETTE_KEY
    palette_policy=configure_palette(os.getenv(PALETTE_KEY,'disabled'),dependencies=(attributes.enabled and description_policy is not None and scoring.profile==DECISION and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE')=='context_18_v1' and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_PROFILE')=='general_context_v1' and os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_RANKING_PROFILE')=='context_relevance_decision_v1'))
    from app.application.recommendation.contextual_selection import contextual_selection
    contextual = contextual_selection()
    context_ranking=os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_RANKING_PROFILE','disabled')
    refinement=os.getenv('SMART_WARDROBE_ASSISTANT_REFINEMENT_PROFILE','disabled')
    if refinement!='disabled':
        from app.application.recommendation.refinement_policy import RefinementPolicy
        if (refinement!='optional_refinement_v1' or context_ranking!='context_relevance_decision_v1'
            or os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE','legacy_8_v1')!='context_18_v1'
            or os.getenv('SMART_WARDROBE_ASSISTANT_ENABLED','false').lower()!='true'):
            raise ValueError('Invalid optional refinement configuration.')
        RefinementPolicy.load()
    if context_ranking!='disabled':
        from app.application.recommendation.context_relevance_policy import ContextRelevancePolicy,PROFILE
        from app.application.recommendation.assistant_scoring_selection import DECISION
        if (context_ranking!=PROFILE or scoring.profile!=DECISION
                or os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_PROFILE')!='general_context_v1'
                or os.getenv('SMART_WARDROBE_ASSISTANT_SUITABILITY_ENABLED','false').lower()!='true'):
            raise ValueError('Invalid context ranking/profile combination.')
        ContextRelevancePolicy.load(bundle_id=os.getenv('SMART_WARDROBE_ASSISTANT_CONTEXT_BUNDLE','legacy_8_v1'))
    from app.application.ports.chat_history_runtime import configure_chat_history_service
    from app.application.chat_history.chat_history_service import ChatHistoryService
    from app.infrastructure.persistence.chat_history_query_adapter import SqliteChatHistoryQuery
    configure_chat_history_service(ChatHistoryService(SqliteChatHistoryQuery()))
    import os
    from app.application.ports.homepage_runtime import configure_homepage_service
    from app.application.recommendation.homepage_recommendation_service import HomepageRecommendationService
    from app.application.recommendation.recommendation_engine import RecommendationEngine
    from app.infrastructure.persistence.recommendation_repository_adapter import SqliteRecommendationRepository
    from app.application.ports.recommendation_runtime import configure_recommendation_query
    from app.infrastructure.persistence.confirmed_garment_query_adapter import get_confirmed_garment_query
    configure_recommendation_query(get_confirmed_garment_query())
    from app.application.ports.recommendation_runtime import configure_transaction_garment_query
    from app.infrastructure.persistence.confirmed_garment_query_adapter import SqliteConfirmedGarmentQuery
    configure_transaction_garment_query(SqliteConfirmedGarmentQuery)
    configure_homepage_service(
        HomepageRecommendationService(RecommendationEngine(get_confirmed_garment_query()), SqliteRecommendationRepository())
        if os.getenv("SMART_WARDROBE_HOMEPAGE_ENABLED", "false").lower() == "true" else None
    )
    from app.application.ports.assistant_runtime import configure_assistant_service
    configure_assistant_service(None)
    if os.getenv("SMART_WARDROBE_ASSISTANT_ENABLED","false").lower() == "true":
        from app.application.nlp.nlp_interpreter import NLPInterpreter
        from app.application.recommendation.request_candidate_engine import RequestCandidateEngine
        from app.application.recommendation.outfit_assistant_service import OutfitAssistantService
        from app.application.recommendation.assistant_scoring_selection import ENVIRONMENT_KEY, DEFERRED
        from app.application.recommendation.suitability_request_evaluator import SuitabilityRequestEvaluator
        from app.infrastructure.persistence.active_preference_query_adapter import SqliteActivePreferenceQuery
        evaluator = SuitabilityRequestEvaluator if os.getenv("SMART_WARDROBE_ASSISTANT_SUITABILITY_ENABLED","false").lower() == "true" else None
        interpreter = NLPInterpreter()
        if contextual is not None:
            # Both opt-in profiles supply paired interpretation and fresh evaluator construction.
            interpreter, evaluator = contextual
        attribute_pipeline=None
        repository=SqliteRecommendationRepository()
        if attributes.enabled:
            from app.application.recommendation.attribute_request_pipeline import AttributeRequestPipeline
            attribute_pipeline=AttributeRequestPipeline(interpreter,description_policy)
            if language_profile!='disabled':
                from app.application.recommendation.conversational_request_pipeline import select_language
                interpreter,attribute_pipeline=select_language(language_profile,description_policy,interpreter)
            repository=SqliteRecommendationRepository(description_policy=description_policy)
        from app.infrastructure.persistence.attribute_preference_query_adapter import SqliteAttributePreferenceQuery
        preference_query=SqliteAttributePreferenceQuery(repository.database_path,preference_policy) if preference_policy is not None else None
        repository.preference_policy=preference_policy
        repository.compatibility_policy=palette_policy
        repository.attribute_preference_query=preference_query
        assistant=OutfitAssistantService(interpreter,RequestCandidateEngine(get_confirmed_garment_query(),evaluator_factory=evaluator),SqliteActivePreferenceQuery(),repository,scoring_profile=scoring.profile,execution_engine=execution.engine,context_ranking_profile=context_ranking,refinement_profile=refinement,attribute_pipeline=attribute_pipeline,preference_policy=preference_policy,attribute_preference_query=preference_query,compatibility_policy=palette_policy,garment_refinement_profile=os.getenv('SMART_WARDROBE_GARMENT_ONLY_REFINEMENT_PROFILE','disabled'))
        if local_profile==LOCAL_PROFILE:
            from app.application.recommendation.request_local_soft_workflow import InternalLocalPreferenceWorkflow
            from app.domain.value_objects.request_local_source_codec import VERSION as SOURCE_CODEC
            from app.application.recommendation.local_preference_assistant import LocalPreferenceAssistant
            local_workflow=InternalLocalPreferenceWorkflow(source_codec=SOURCE_CODEC)
            repository._local_preference_workflow=local_workflow
            assistant.local_preferences=LocalPreferenceAssistant(repository,local_workflow,execution.engine)
        if normalization_profile==NORMAL_PROFILE:
            from app.application.recommendation.normalized_workflow_v1 import NormalizedWorkflow
            assistant.input_normalization=NormalizedWorkflow(repository,execution.engine)
        if composition_profile==COMPOSE_PROFILE:
            from app.application.recommendation.compositional_workflow_v1 import CompositionalWorkflow
            assistant.input_composition=CompositionalWorkflow(repository,execution.engine)
        configure_assistant_service(assistant)
    subtype_profile=os.getenv('SMART_WARDROBE_VERIFIED_SUBTYPE_PROFILE','disabled')
    subtype_store=None
    if subtype_profile not in ('disabled','verified_subtype_v1'):raise ValueError('Unknown verified subtype profile.')
    subtype_category=os.getenv(CATEGORY_KEY,'disabled')=='gender_category_subtype_v2'
    if (subtype_profile!='disabled')!=subtype_category:raise ValueError('Inconsistent subtype eligibility profiles.')
    if subtype_category:
        if not (attributes.enabled and description_policy is not None and language_profile=='conversational_language_v1'):raise ValueError('Verified subtype dependencies unavailable.')
        from app.infrastructure.persistence.garment_subtype_repository import SqliteGarmentSubtypeStore
        from app.domain.value_objects.verified_garment_subtype import registry
        registry();subtype_store=SqliteGarmentSubtypeStore()
        with postgresql_repository.connection() as subtype_conn:subtype_store.initialize(subtype_conn)
    configure_workflow(WorkflowRuntime(
        database=LocalWorkflowRepository(), media=ProtectedMediaAdapter(),
        segmentation=get_garment_adapter, standardisation=get_standardisation_adapter,
        attributes=get_attribute_adapter, confirmed_writer=WardrobeWriter(),
        mirror=reconstruct_mirrored_garment_png,
        description_policy=description_policy, category_policy=category_policy, subtype_store=subtype_store,
    ))
    configure_visualisation(VisualisationRuntime(
        repository=LocalWorkflowRepository(),
        media=ProtectedMediaAdapter(),
        adapter=get_vton_adapter,
        gpu_slot=gpu_inference_slot,
        configuration=lambda: VTONConfiguration(
            width=VTON_WIDTH, height=VTON_HEIGHT,
            steps=VTON_INFERENCE_STEPS, guidance=VTON_GUIDANCE_SCALE,
            seed=VTON_SEED,
        ),
        validate_output=validate_generated_output,
        queue_limit=VTON_QUEUE_LIMIT,
    ))
