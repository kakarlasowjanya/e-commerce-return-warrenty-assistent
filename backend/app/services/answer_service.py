from backend.app.schemas import AnswerResponse, PolicySource
from backend.app.services.llm_service import (
    INSUFFICIENT_INFORMATION,
    generate_grounded_answer,
)
from backend.app.services.retrieval_service import retrieve_policy_chunks


def answer_policy_question(question: str, brand_name: str) -> AnswerResponse:
    evidence = retrieve_policy_chunks(question, brand_name)
    if not evidence:
        return AnswerResponse(
            brand_name=brand_name,
            answer=INSUFFICIENT_INFORMATION,
            sources=[],
        )
    answer = generate_grounded_answer(question, brand_name, evidence)
    unique_sources: dict[tuple[str, str, int | None], PolicySource] = {}
    for item in evidence:
        source = PolicySource(
            brand_name=item.brand_name,
            source_document=item.source_document,
            page_number=item.page_number,
        )
        unique_sources[(source.brand_name, source.source_document, source.page_number)] = (
            source
        )
    sources = list(unique_sources.values())
    if answer == INSUFFICIENT_INFORMATION:
        return AnswerResponse(
            brand_name=brand_name,
            answer=INSUFFICIENT_INFORMATION,
            sources=sources,
        )
    if brand_name.casefold() not in answer.casefold():
        answer = f"{brand_name}: {answer}"
    if sources:
        citations = "; ".join(
            (
                f"{source.source_document}"
                + (
                    f", page {source.page_number}"
                    if source.page_number is not None
                    else ""
                )
            )
            for source in sources
        )
        answer = f"{answer}\n\nSource: {citations}"
    return AnswerResponse(brand_name=brand_name, answer=answer, sources=sources)


def compare_policy_question(
    question: str,
    brand_names: list[str],
) -> list[AnswerResponse]:
    return [
        answer_policy_question(question, brand_name)
        for brand_name in brand_names
    ]
