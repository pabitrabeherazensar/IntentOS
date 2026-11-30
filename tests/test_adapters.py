import pytest

from sentinel.llm.base import RateLimitError
from sentinel.llm.github_models import GitHubModelsLLM
from sentinel.trackers.github_issues import GitHubIssuesTracker, UnsafeRepo
from sentinel.trackers.render import marker


class Resp:
    def __init__(self, status=200, data=None):
        self.status_code, self._d, self.headers, self.text = status, data, {"content-type": "application/json"}, ""

    def json(self):
        return self._d


class Session:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def _next(self, method, url, **kw):
        self.calls.append((method, url, kw))
        return self.responses.pop(0)

    def post(self, url, **kw):
        return self._next("POST", url, **kw)

    def get(self, url, **kw):
        return self._next("GET", url, **kw)


def test_github_models_returns_text_and_tokens_and_hides_token():
    s = Session([Resp(200, {"choices": [{"message": {"content": "hi"}}], "usage": {"total_tokens": 42}})])
    llm = GitHubModelsLLM(token="SECRET-TOKEN", model="m", session=s)
    r = llm.complete("hello")
    assert (r.text, r.tokens) == ("hi", 42)
    assert "SECRET-TOKEN" not in repr(llm)
    assert s.calls[0][2]["headers"]["Authorization"] == "Bearer SECRET-TOKEN"


def test_github_models_rate_limit_raises_rate_limit_error():
    with pytest.raises(RateLimitError):
        GitHubModelsLLM(token="t", model="m", session=Session([Resp(429, {})])).complete("x")


def tracker(session, own="acme/sentinel"):
    return GitHubIssuesTracker(repo="acme/sandbox", token="t", session=session, own_repo=own)


def test_tracker_refuses_to_write_to_its_own_repo():
    with pytest.raises(UnsafeRepo):
        GitHubIssuesTracker(repo="acme/sentinel", token="t", session=Session([]), own_repo="acme/sentinel")


def test_tracker_create_issue_posts_title_body_labels():
    s = Session([Resp(201, {"html_url": "https://github.com/acme/sandbox/issues/7"})])
    url = tracker(s).create_issue({"title": "T", "body": "B", "labels": ["AI-generated"], "dedupe_key": "k"})
    assert url.endswith("/issues/7")
    m, u, kw = s.calls[0]
    assert m == "POST" and u.endswith("/repos/acme/sandbox/issues")
    assert kw["json"] == {"title": "T", "body": "B", "labels": ["AI-generated"]}


def test_tracker_finds_existing_issue_by_hidden_marker():
    page = [{"html_url": "https://github.com/acme/sandbox/issues/3", "body": "x\n" + marker("k1")},
            {"html_url": "https://github.com/acme/sandbox/issues/4", "body": "y"}]
    t = tracker(Session([Resp(200, page), Resp(200, [])]))
    assert t.find_by_dedupe_key("k1").endswith("/issues/3")
    assert tracker(Session([Resp(200, page), Resp(200, [])])).find_by_dedupe_key("zzz") is None


def test_tracker_add_comment():
    s = Session([Resp(201, {})])
    tracker(s).add_comment("https://github.com/acme/sandbox/issues/3", "AI-generated note")
    assert s.calls[0][1].endswith("/repos/acme/sandbox/issues/3/comments")


def test_tracker_finds_an_issue_it_just_created_even_if_the_list_api_lags():
    s = Session([Resp(201, {"html_url": "https://github.com/acme/sandbox/issues/9"}), Resp(200, [])])
    t = tracker(s)
    t.create_issue({"title": "T", "body": "B", "labels": [], "dedupe_key": "k9"})
    assert t.find_by_dedupe_key("k9").endswith("/issues/9")
    assert len(s.calls) == 1  # no list call needed
