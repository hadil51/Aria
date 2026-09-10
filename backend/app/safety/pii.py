from dataclasses import dataclass, field
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


ENTITY_TYPES = [
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "US_SSN",
    "PERSON",
    "IP_ADDRESS",
]


@dataclass
class RedactionResult:
    text: str
    redacted: bool
    entities: list[dict] = field(default_factory=list)


@lru_cache(maxsize=1)
def _analyzer() -> AnalyzerEngine:
    return AnalyzerEngine()


@lru_cache(maxsize=1)
def _anonymizer() -> AnonymizerEngine:
    return AnonymizerEngine()


def redact(text: str) -> RedactionResult:
    if not text:
        return RedactionResult(text="", redacted=False, entities=[])
    analyzer = _analyzer()
    anonymizer = _anonymizer()
    results = analyzer.analyze(text=text, language="en", entities=ENTITY_TYPES)
    if not results:
        return RedactionResult(text=text, redacted=False, entities=[])
    anonymized = anonymizer.anonymize(
        text=text,
        analyzer_results=results,
        operators={"DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})},
    )
    entities = [
        {
            "type": r.entity_type,
            "start": r.start,
            "end": r.end,
            "score": round(float(r.score), 3),
        }
        for r in results
    ]
    return RedactionResult(text=anonymized.text, redacted=True, entities=entities)
