from __future__ import annotations

from contexthub.embeddings.local_provider import StubEmbeddingProvider
from contexthub.embeddings.openai_compatible_provider import OpenAICompatibleEmbeddingProvider
from contexthub.models import ProjectConfig


def build_embedding_provider(config: ProjectConfig):
    provider = config.embedding.provider
    if provider == "openai_compatible":
        if not config.embedding.base_url or not config.embedding.api_key:
            raise ValueError(
                "OpenAI-compatible embeddings require base_url and api_key")
        return OpenAICompatibleEmbeddingProvider(
            base_url=config.embedding.base_url,
            api_key=config.embedding.api_key,
            model=config.embedding.model,
        )
    return StubEmbeddingProvider(model=config.embedding.model)
