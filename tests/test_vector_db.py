from types import SimpleNamespace

from qdrant_client.models import Distance

import vector_db


class FakeQdrantClient:
    instances: list["FakeQdrantClient"] = []

    def __init__(self, url, timeout):
        self.url = url
        self.timeout = timeout
        self.exists = False
        self.created = None
        self.upserted = None
        self.search_args = None
        self.search_results = []
        FakeQdrantClient.instances.append(self)

    def collection_exists(self, name):
        return self.exists

    def create_collection(self, collection_name, vectors_config):
        self.created = (collection_name, vectors_config)

    def upsert(self, collection_name, points):
        self.upserted = (collection_name, points)

    def search(self, **kwargs):
        self.search_args = kwargs
        return self.search_results


def _patch(monkeypatch, exists=False, results=None):
    def factory(url, timeout):
        client = FakeQdrantClient(url, timeout)
        client.exists = exists
        client.search_results = results or []
        return client

    FakeQdrantClient.instances.clear()
    monkeypatch.setattr(vector_db, "QdrantClient", factory)
    return FakeQdrantClient


def test_creates_3072_cosine_collection(monkeypatch):
    _patch(monkeypatch)

    vector_db.QdrantStorage()

    client = FakeQdrantClient.instances[0]
    name, cfg = client.created
    assert name == "docs"
    assert cfg.size == 3072
    assert cfg.distance == Distance.COSINE


def test_qdrant_url_reads_env(monkeypatch):
    monkeypatch.setenv("QDRANT_URL", "http://qdrant.internal:6333")
    _patch(monkeypatch, exists=True)

    vector_db.QdrantStorage()

    assert FakeQdrantClient.instances[0].url == "http://qdrant.internal:6333"


def test_upsert_builds_points(monkeypatch):
    _patch(monkeypatch, exists=True)
    store = vector_db.QdrantStorage()

    store.upsert(
        ["id-1", "id-2"], [[0.1, 0.2], [0.3, 0.4]], [{"text": "a"}, {"text": "b"}]
    )

    collection, points = FakeQdrantClient.instances[0].upserted
    assert collection == "docs"
    assert [p.id for p in points] == ["id-1", "id-2"]
    assert [p.payload for p in points] == [{"text": "a"}, {"text": "b"}]


def test_search_deduplicates_sources_and_skips_empty_text(monkeypatch):
    results = [
        SimpleNamespace(payload={"text": "chunk A", "source": "a.pdf"}),
        SimpleNamespace(payload={"text": "chunk B", "source": "a.pdf"}),
        SimpleNamespace(payload={"text": "", "source": "b.pdf"}),
    ]
    _patch(monkeypatch, exists=True, results=results)
    store = vector_db.QdrantStorage()

    found = store.search([0.1] * 3072, top_k=3)

    assert found == {"contexts": ["chunk A", "chunk B"], "sources": ["a.pdf"]}
    args = FakeQdrantClient.instances[0].search_args
    assert args["with_payload"] is True
    assert args["limit"] == 3
