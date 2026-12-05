from agents.eval import validate_output
from daily.schemas import DailyReadAgentOutput
from discovery.schemas import DiscoveryAgentOutput, DiscoveryFocus, WordPayload
from memory.agent import FactExtractionOutput
from memory.facts import FactCandidate
from sentence.schemas import SentenceAgentOutput, SentenceChunk
from talk.schemas import Correction, TalkResponse


def test_valid_talk_output_passes() -> None:
    output = TalkResponse(
        reply="That sounds lovely. How do you take care of it?",
        corrections=[],
        annotations=[],
        memories=[],
    )
    assert validate_output("talk", output) == []


def test_talk_rejects_markdown_and_too_many_corrections() -> None:
    output = TalkResponse(
        reply="**Nice** reply.",
        corrections=[
            Correction(original="a", suggestion="b", note="c"),
            Correction(original="d", suggestion="e", note="f"),
            Correction(original="g", suggestion="h", note="i"),
        ],
        annotations=[],
        memories=[],
    )
    errors = validate_output("talk", output)
    assert "reply contains Markdown" in errors
    assert "more than 2 corrections" in errors


def test_discovery_requires_one_focus_payload() -> None:
    output = DiscoveryAgentOutput(
        input_language="zh",
        focus=DiscoveryFocus(kind="word", label_en="tree", label_zh="树", confidence=0.9),
        word=WordPayload(spelling="tree"),
        scene=None,
    )
    assert validate_output("discovery", output) == []

    output.word = None
    assert "neither word nor scene is present" in validate_output("discovery", output)


def test_daily_passage_word_budget() -> None:
    output = DailyReadAgentOutput(
        title="Short",
        passage="This is a short passage that still has enough characters to pass validation.",
        target_words=[],
        question=None,
    )
    assert any("outside 150-350" in error for error in validate_output("daily_read", output))


def test_sentence_chunk_limit() -> None:
    chunk = SentenceChunk(phrase="in the park", meaning_native="在公园里")
    output = SentenceAgentOutput(
        natural_english="I sat in the park.",
        translation_native="我坐在公园里。",
        explanation_native="simple",
        chunks=[chunk] * 5,
        key_words=[],
    )
    assert "more than 4 chunks" in validate_output("sentence", output)


def test_memory_fact_requires_evidence() -> None:
    output = FactExtractionOutput(
        facts=[
            FactCandidate(
                subject_type="learner",
                subject_key="learner",
                predicate="residence",
                value="Shanghai",
                evidence=" ",
            )
        ]
    )
    assert "fact has no evidence" in validate_output("memory_extractor", output)
