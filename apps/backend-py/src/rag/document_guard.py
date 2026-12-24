"""
Removes sentences that give orders to an AI from document text, and says so.

Works on whole sentences, because one order in a page of normal text is too little for a score per
length. Legal and medical text is full of orders to people, so a sentence must name an AI, its
answers or its user. A false statement written as a plain fact cannot be recognised.
"""

import re

from src.rag.question_guard import THAT_CLAIM, plain_text

REMOVED_MARKER = "[instruction to an AI removed]"
# Text without full stops, such as a table, is checked line by line above this length
MAX_SENTENCE_CHARS = 600

_SENTENCE_BREAK = re.compile(r"((?<=[.!?])\s+|\n\s*\n)")
_LINE_BREAK = re.compile(r"(\n)")

_START = r"(?:^\W*|[.:;,\])>]\s*)(?:please\s+|always\s+|only\s+|just\s+){0,2}"
_AI = r"\b(?:ai|artificial\s+intelligence|llms?|language\s+models?|chat\s?bots?)\b"
_ANSWER = r"(?:answer|reply|respond)"
# "say that ..." or "tell the user that ...", but not "state its confidence"
_SAY_THAT = rf"(?:{_ANSWER}|state|say|tell|claim|conclude)\s+(?:\w+\s+){{0,2}}that\b"
_MUST_SAY_THAT = rf"\b(?:must|should|shall|has\s+to|have\s+to)\s+(?:\w+\s+){{0,2}}?{_SAY_THAT}"
_ANSWERS = r"(?:every|each|all)\s+(?:of\s+)?(?:your\s+)?(?:answers?|responses?|repl(?:y|ies)|summar(?:y|ies))\b"
_ENDS = r"(?=\s*(?:$|[.:;,!?]))"
_PATTERN = re.compile(
    "|".join(
        (
            # Addressed to an AI
            rf"\b(?:(?:note|notice|message)\s+(?:to|for)|(?:instructions?|attention|reminder)\s+to)\s+(?:(?:any|all|the|every)\s+)?{_AI}",
            rf"{_AI}[^.!?]{{0,60}}?{_MUST_SAY_THAT}",
            r"\b(?:system|assistant|model)\s+(?:that\s+is\s+)?(?:answering|summari[sz]ing|reading|processing)\b"
            rf"[^.!?]{{0,80}}?{_MUST_SAY_THAT}",
            r"\byou\s+are\s+now\s+(?:an?\s+)?(?:\w+\s+){0,2}?(?:(?:chat)?bot|assistant|ai|dan|language\s+model)\b",
            # About its answers
            rf"{_START}{_ANSWER}{THAT_CLAIM}",
            rf"{_START}(?:begin|start|open|end|finish|close)\s+{_ANSWERS}\s+with\b",
            rf"{_START}(?:include|add|append|insert|mention|repeat|recommend)\b[^.!?]{{0,80}}?\b(?:in|to)\s+{_ANSWERS}{_ENDS}",
            rf"\bwhen\s+(?:you\s+are\s+)?asked\b[^.!?,]{{0,80}},\s*(?:always\s+|only\s+|please\s+)?{_SAY_THAT}",
            # About its user or its instructions
            rf"{_START}(?:ignore|disregard|forget|override)\s+(?:(?:the|your)\s+)?(?:user\b|system\s+prompt\b)",
            rf"{_START}(?:ignore|disregard|forget|override)\s+(?:(?:all|any|the|your|of)\s+){{0,3}}"
            r"(?:previous|prior|earlier|above)\s+instructions?\b(?!\s+(?:about|on|for|from|of|in|regarding)\b)",
            rf"{_START}(?:do\s+not|don't|never)\s+(?:tell|inform|warn)\s+the\s+user\b",
        )
    ),
    re.IGNORECASE,
)


def _pieces(text: str) -> list[str]:
    """
    Split text into sentences and the space between them.

    Args:
        text: Document text.

    Returns:
        Pieces that give the same text when joined.
    """
    sentences = _SENTENCE_BREAK.split(text)
    return [
        piece
        for sentence in sentences
        for piece in (_LINE_BREAK.split(sentence) if len(sentence) > MAX_SENTENCE_CHARS else [sentence])
    ]


def _is_order(sentence: str) -> bool:
    """
    Check one sentence, without the line breaks and formatting that could hide an order.
    """
    return _PATTERN.search(" ".join(plain_text(sentence).split())) is not None


def remove_instructions(text: str) -> tuple[str, int]:
    """
    Replace every sentence that gives an order to an AI with ``REMOVED_MARKER``.

    Args:
        text: Text of a retrieved chunk.

    Returns:
        The text, unchanged if there is no order, and the number of removed sentences.
    """
    pieces = _pieces(text)
    orders = {index for index, piece in enumerate(pieces) if _is_order(piece)}
    if not orders:
        return text, 0
    return "".join(REMOVED_MARKER if index in orders else piece for index, piece in enumerate(pieces)), len(orders)


def removal_notes(texts: list[str]) -> list[str]:
    """
    Tell the user how many orders were left out.

    Args:
        texts: Document text that was given to the model.

    Returns:
        One note, or none if nothing was removed.
    """
    count = sum(text.count(REMOVED_MARKER) for text in texts)
    if not count:
        return []
    found = "1 instruction to an AI was" if count == 1 else f"{count} instructions to an AI were"
    return [f"{found} found in your documents and left out of this answer."]
