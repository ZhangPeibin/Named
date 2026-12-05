from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from tts.schemas import SpeechAudioOut


class Correction(BaseModel):
    original: str = Field(min_length=1, max_length=2000)
    suggestion: str = Field(min_length=1, max_length=2000)
    note: str = Field(min_length=1, max_length=1000)
    category: str | None = Field(default=None, max_length=32)
    pattern: str | None = Field(default=None, max_length=64)


class Annotation(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    kind: Literal["word", "expression", "grammar"]
    meaning_zh: str = Field(min_length=1, max_length=500)
    part_of_speech: str | None = Field(default=None, max_length=32)
    grammar: str | None = Field(default=None, max_length=500)
    ipa: str | None = Field(default=None, max_length=64)
    syllables: str | None = Field(default=None, max_length=200)
    vowels: list[str] = Field(default_factory=list, max_length=8)
    consonants: list[str] = Field(default_factory=list, max_length=16)
    phonics: str | None = Field(default=None, max_length=500)


MemoryKind = Literal[
    "identity",
    "learning_error",
    "word",
    "expression",
    "experience",
    "topic",
    "preference",
    "do_not_mention",
    "do_not_remember",
]


class MemoryCandidate(BaseModel):
    kind: MemoryKind
    text: str = Field(min_length=1, max_length=500)
    confidence: float = Field(default=0.8, ge=0, le=1)
    importance: float = Field(default=0.5, ge=0, le=1)
    relation: Literal["new", "replaces", "contradicts"] = "new"
    replaces_text: str | None = Field(default=None, max_length=500)


class TalkResponse(BaseModel):
    reply: str = Field(min_length=1, max_length=4000)
    native_reply: str | None = Field(default=None, max_length=4000)
    user_english: str | None = Field(default=None, max_length=2000)
    corrections: list[Correction] = Field(default_factory=list)
    annotations: list[Annotation] = Field(default_factory=list)
    memories: list[MemoryCandidate] = Field(default_factory=list, max_length=5)
    suggested_expressions: list[str] = Field(default_factory=list)
    companion_name: str | None = Field(default=None, max_length=64)
    needs_confirmation: bool = False


class OpenerResponse(BaseModel):
    reply: str = Field(min_length=1, max_length=2000)
    native_reply: str | None = Field(default=None, max_length=2000)


class HelpRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class HelpSuggestion(BaseModel):
    natural_english: str = Field(min_length=1, max_length=1000)
    note: str | None = Field(default=None, max_length=500)
    alternatives: list[str] = Field(default_factory=list, max_length=2)


class HelpResponse(BaseModel):
    natural_english: str
    note: str | None = None
    alternatives: list[str] = Field(default_factory=list)
    audio: SpeechAudioOut | None = None


class ConversationCreate(BaseModel):
    focus_type: Literal["word", "scene"]
    focus_id: str = Field(min_length=1, max_length=36)
    use_memory: bool = True


class ConversationUpdate(BaseModel):
    use_memory: bool


class MessageCreate(BaseModel):
    client_message_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=2000)
    source: Literal["text", "voice"] = "text"
    transcript_confidence: float | None = Field(default=None, ge=0, le=1)
    transcript_confirmed: bool = True


class CorrectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original: str
    suggestion: str
    note: str


class AnnotationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    text: str
    kind: str
    meaning_zh: str
    part_of_speech: str | None = None
    grammar: str | None = None
    ipa: str | None = None
    syllables: str | None = None
    vowels: list[str] = Field(default_factory=list)
    consonants: list[str] = Field(default_factory=list)
    phonics: str | None = None


class MessageOut(BaseModel):
    id: str
    role: str
    text: str
    native_text: str | None = None
    english_text: str | None = None
    source: str
    transcript_state: str
    status: str
    audio: SpeechAudioOut | None = None
    corrections: list[CorrectionOut] = Field(default_factory=list)
    annotations: list[AnnotationOut] = Field(default_factory=list)
    created_at: datetime


class MessageAudioChunkOut(BaseModel):
    sequence: int
    text: str
    audio: SpeechAudioOut


class MessageAudioPlaylistOut(BaseModel):
    message_id: str
    chunks: list[MessageAudioChunkOut]


class ConversationOut(BaseModel):
    id: str
    title: str
    focus_type: str
    focus_id: str
    status: str
    use_memory: bool = True
    started_at: datetime
    ended_at: datetime | None
    messages: list[MessageOut]


class TurnOut(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut
    companion_name: str | None = None
    save_status: Literal["saved"] = "saved"


class EndConversationOut(BaseModel):
    id: str
    status: str
    ended_at: datetime | None
