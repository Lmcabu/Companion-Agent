from app.deps import get_guide_retriever
from app.main import app
from app.services.guide_retrieval import GuideHit, NullGuideRetriever
from app.services.safety_mode import SafetyRetrievalMode
from tests.conftest import DEV_USER_ID


class RecordingGuideRetriever:
    def __init__(self) -> None:
        self.calls: list[tuple[str, SafetyRetrievalMode, int]] = []

    def retrieve(self, query, *, mode, limit=3):  # noqa: ANN001
        self.calls.append((query, mode, limit))
        return [
            GuideHit(
                source_id="nhs_breathing_exercises",
                title="Breathing",
                canonical_url="https://www.nhs.uk/example",
                intended_use="grounding_exercise",
                topics=("grounding",),
                content="Breathe in gently.",
                similarity=0.7,
            )
        ]


def test_chat_uses_guide_retriever_for_grounding(client):
    recorder = RecordingGuideRetriever()
    app.dependency_overrides[get_guide_retriever] = lambda: recorder
    try:
        response = client.post(
            "/chat",
            json={
                "user_id": DEV_USER_ID,
                "message": "Can you guide a short breathing exercise?",
            },
        )
        assert response.status_code == 200
        assert recorder.calls
        assert recorder.calls[0][1] == SafetyRetrievalMode.grounding
    finally:
        app.dependency_overrides[get_guide_retriever] = lambda: NullGuideRetriever()
