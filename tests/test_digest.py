from ib_tracker.pipeline import format_digest, write_digest

JOBS = [
    {"bank": "Morgan Stanley", "title": "2027 Global Markets Analyst", "division": "Markets / Sales & Trading",
     "loc": "New York, NY", "posted": "Posted Today", "link": "https://example.com/ms"},
    {"bank": "Citi", "title": "2027 Investment Banking Analyst", "division": "Investment Banking",
     "loc": "", "posted": "", "link": "https://example.com/citi"},
]


def test_empty_digest_is_empty():
    assert format_digest([], "2027") == ""


def test_digest_groups_ib_first_and_links_each_role():
    text = format_digest(JOBS, "2027")
    assert "2 new entry-level opening(s)" in text
    assert text.index("### Investment Banking") < text.index("### Markets / Sales & Trading")
    assert "[2027 Investment Banking Analyst](https://example.com/citi)" in text
    assert "(New York, NY) · Posted Today" in text


def test_write_digest_removes_stale_file_when_nothing_new(tmp_path):
    path = tmp_path / "digest.md"
    write_digest(path, JOBS, "2027")
    assert path.exists()
    write_digest(path, [], "2027")
    assert not path.exists()
