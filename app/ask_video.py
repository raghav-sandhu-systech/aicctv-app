from __future__ import annotations

from app.models import AnalysisResult, AskVideoResponse, ConversationTurn
from app.agent import AegisAgent

agent = AegisAgent()


def answer_question(
    result: AnalysisResult,
    question: str,
    history: list[ConversationTurn] | None = None,
) -> AskVideoResponse:
    return agent.answer(result, question, history=history)
