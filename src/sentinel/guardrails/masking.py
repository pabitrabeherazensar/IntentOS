"""The one mask() function (DAT-2, DAT-8, PRN-3). Presidio + small spaCy model.

Names and emails come from Presidio. Client identifiers and known team names are
added as deny lists, because NER can miss names in short chat lines.
"""
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine, PatternRecognizer
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

CLIENT_IDENTIFIERS = ["Northwind Traders", "Northwind"]
KNOWN_NAMES = ["Priya Natarajan", "Tom Becker", "Aisha Khan", "Marcus Lindqvist", "Elena Rossi"]

_OPERATORS = {
    "PERSON": OperatorConfig("replace", {"new_value": "<PERSON>"}),
    "EMAIL_ADDRESS": OperatorConfig("replace", {"new_value": "<EMAIL>"}),
    "CLIENT": OperatorConfig("replace", {"new_value": "<CLIENT>"}),
}


@lru_cache(maxsize=1)
def _engines():
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])
    analyzer.registry.add_recognizer(PatternRecognizer("CLIENT", deny_list=CLIENT_IDENTIFIERS))
    analyzer.registry.add_recognizer(PatternRecognizer("PERSON", deny_list=KNOWN_NAMES))
    return analyzer, AnonymizerEngine()


def mask(text: str) -> str:
    analyzer, anonymizer = _engines()
    found = analyzer.analyze(text=text, language="en",
                             entities=["PERSON", "EMAIL_ADDRESS", "CLIENT"])
    return anonymizer.anonymize(text=text, analyzer_results=found, operators=_OPERATORS).text
