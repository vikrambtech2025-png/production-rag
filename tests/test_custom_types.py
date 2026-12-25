import custom_types


def test_models_round_trip():
    chunk = custom_types.RAGChunkAndSrc(chunks=["a", "b"], source_id="doc.pdf")
    assert chunk.model_dump() == {"chunks": ["a", "b"], "source_id": "doc.pdf"}

    assert custom_types.RAGUpsertResult(ingested=2).ingested == 2
    assert custom_types.RAGSearchResult(
        contexts=["x"], sources=["doc.pdf"]
    ).sources == ["doc.pdf"]

    answer = custom_types.RAQQueryResult(
        answer="ok", sources=["doc.pdf"], num_contexts=1
    )
    assert answer.model_dump()["num_contexts"] == 1
