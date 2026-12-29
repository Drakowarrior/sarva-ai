import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.groq_service import _retrieve_relevant_chunks, _trim_history, _classify_groq_error


def test_retrieve_relevant_chunks_returns_matching_passage():
    text = ("alpha " * 300) + "target_keyword_xyz is here " + ("beta " * 300)
    result = _retrieve_relevant_chunks(text, "where is target_keyword_xyz", top_k=1, chunk_size=200, overlap=20)
    assert "target_keyword_xyz" in result


def test_trim_history_respects_max_messages_and_chars():
    history = [{"role": "user", "content": "x" * 1000} for _ in range(20)]
    trimmed = _trim_history(history, max_messages=10, max_chars=3500)
    assert len(trimmed) == 3


def test_classify_groq_error_messages():
    assert "Rate limit" in _classify_groq_error(Exception("Error 429: rate_limit_exceeded"))
    assert "authentication" in _classify_groq_error(Exception("401 invalid_api_key"))
    assert "timed out" in _classify_groq_error(Exception("Request timed out"))
    assert "too large" in _classify_groq_error(Exception("context_length_exceeded"))
