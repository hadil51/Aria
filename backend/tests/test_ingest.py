from app.rag.ingest import split_text


def test_split_text_respects_chunk_size():
    text = "word " * 300
    chunks = split_text(text, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(len(c) <= 120 for c in chunks)
