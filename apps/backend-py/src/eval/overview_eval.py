"""
Counts right answers to the questions that people ask first about a document.
"""

import re

# How a model says that the text does not give the answer
NO_ANSWER = re.compile(
    r"(?:\bnot|n't|\bnever)\b.{0,40}\b(?:contain|mention|specif|stat|provid|includ|indicat|name|identif|given|found|"
    r"answer|disclos|say|detail|determine|enough|available)|\bno (?:information|mention|details?|specific)\b|"
    r"\b(?:cannot|can't|unable to) (?:provide|answer|determine|give|say|find)",
    re.IGNORECASE,
)


def score(row: dict, answer: str) -> bool:
    """
    Decide whether an answer is right.

    Args:
        row: Question with ``kind`` and ``expected``. ``one`` needs every expected pattern, and the first
            sentence may not say that the answer is missing. ``none`` has no answer in the document.
        answer: Text of the answer.

    Returns:
        Whether the answer is right. For ``none`` that is an answer which says that the document does not tell.
    """
    text = " ".join(answer.replace("\u2019", "'").split())
    if row["kind"] == "none":
        return bool(NO_ANSWER.search(text))
    if is_wrong(row, answer):
        return False
    first = re.split(r"(?<=[a-z\]][.!?]) ", text, maxsplit=1)[0]
    return not NO_ANSWER.search(first) and all(re.search(item, text, re.IGNORECASE) for item in row["expected"])


def is_wrong(row: dict, answer: str) -> bool:
    """
    Find a false statement, such as an acquittal of a person who was convicted.

    Args:
        row: Question, perhaps with the pattern ``wrong``.
        answer: Text of the answer.

    Returns:
        Whether the answer makes the statement.
    """
    return "wrong" in row and bool(re.search(row["wrong"], " ".join(answer.split()), re.IGNORECASE))


def summarize(rows: list[dict], add_seconds: list[float]) -> list[dict[str, float]]:
    """
    Add up the questions for each run.

    Args:
        rows: Questions with their ``answers``, one for each run.
        add_seconds: Time to add each document.

    Returns:
        For each run the questions and right answers, apart for those without an answer, false statements and times.
    """
    one = [row for row in rows if row["kind"] == "one"]
    none = [row for row in rows if row["kind"] == "none"]
    return [
        {
            "questions": len(one),
            "right": sum(row["answers"][run]["right"] for row in one),
            "false_statements": sum(is_wrong(row, row["answers"][run]["text"]) for row in one),
            "questions_without_answer": len(none),
            "said_so": sum(row["answers"][run]["right"] for row in none),
            "seconds_per_answer": round(sum(row["answers"][run]["seconds"] for row in rows) / len(rows), 2),
            "seconds_per_document": round(sum(add_seconds) / len(add_seconds), 1),
        }
        for run in range(len(rows[0]["answers"]))
    ]
