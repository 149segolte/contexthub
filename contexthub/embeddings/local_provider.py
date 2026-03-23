from __future__ import annotations


class StubEmbeddingProvider:
    def __init__(self, model: str = "debug") -> None:
        self._model = model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), float(sum(map(ord, text[:25])) % 997)] for text in texts]

    def model_name(self) -> str:
        return self._model
