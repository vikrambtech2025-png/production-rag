from types import SimpleNamespace

import data_loader


class FakePDFReader:
    def __init__(self, texts: list[str | None]):
        self.texts = texts

    def load_data(self, file):
        return [SimpleNamespace(text=t) for t in self.texts]


def test_load_and_chunk_pdf_splits_and_skips_empty_docs(monkeypatch):
    paragraph = ("Sentence about retrieval augmented generation. " * 200).strip()
    monkeypatch.setattr(
        data_loader, "PDFReader", lambda: FakePDFReader([paragraph, None, ""])
    )

    chunks = data_loader.load_and_chunk_pdf("dummy.pdf")

    assert len(chunks) > 1
    assert all(isinstance(c, str) and c.strip() for c in chunks)
    assert max(len(c) for c in chunks) < len(paragraph)


def test_embed_texts_uses_configured_model(monkeypatch):
    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)
        data = [SimpleNamespace(embedding=[0.1, 0.2, 0.3]) for _ in kwargs["input"]]
        return SimpleNamespace(data=data)

    monkeypatch.setattr(data_loader.client.embeddings, "create", fake_create)

    result = data_loader.embed_texts(["hello", "world"])

    assert captured["model"] == "text-embedding-3-large"
    assert captured["input"] == ["hello", "world"]
    assert result == [[0.1, 0.2, 0.3], [0.1, 0.2, 0.3]]


def test_embed_dim_matches_qdrant_default():
    assert data_loader.EMBED_DIM == 3072
