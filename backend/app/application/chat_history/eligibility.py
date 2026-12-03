"""The existing definition of a completed recommendation history record."""
COMPLETED_HISTORY_FROM = """
FROM nlp_chats c JOIN recommendations r ON r.chat_id=c.id AND r.user_id=c.user_id
WHERE c.user_id=? AND c.status='completed' AND c.completed_at IS NOT NULL
AND (r.profile_id=c.profile_id OR r.profile_id IS NULL AND c.profile_id IS NULL)
AND length(trim(c.request_text, char(9)||char(10)||char(13)||' '))>0
AND r.status IN ('available','saved') AND r.recommendation_type IN ('assistant','wardrobe_outfit')
AND EXISTS(SELECT 1 FROM recommendation_items i WHERE i.recommendation_id=r.id)
AND NOT EXISTS(SELECT 1 FROM recommendations other WHERE other.chat_id=c.id AND other.id<>r.id)
"""
