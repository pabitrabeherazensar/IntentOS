"""Offline stand-in for a model. It reads only what the prompt contains and knows the demo examples only."""
import json


def scripted_model(prompt: str) -> str:
    """Offline stand-in for the model. It reads only what the prompt contains."""
    p = prompt.lower()
    if "most comparable in effort" in p:
        return json.dumps({"comparable_ids": ["SP1-03", "SP1-04", "SP2-01"]})
    if "automation test failed" in p:
        return json.dumps({"title": "Login returns a server error", "severity": "major"})
    quote = "single sign-on" if "single sign-on" in p else "saved cards at checkout"
    if "user stories" in p:
        return json.dumps({"stories": [{
            "title": "Single sign-on for company accounts" if "single sign-on" in p else "Pay with a saved card",
            "given": [{"text": "a customer with a company account", "quote": ""}],
            "when": [{"text": "they choose to sign in with it", "quote": quote}],
            "then": [{"text": "they are signed in without a separate password", "quote": quote}],
            "open_questions": ["Which identity provider does the client use?"]}]})
    clause = "C-03" if "single sign-on" in p else "C-06"
    return json.dumps({"classification": "new_scope", "baseline_refs": [clause], "confidence": 0.9})
