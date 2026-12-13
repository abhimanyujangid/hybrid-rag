"""Count tokens the way the embedding model does."""
from functools import lru_cache
from typing import Callable

from app.core.config import settings


@lru_cache(maxsize=1)
def token_counter(model_name: str = settings.embedding_model) -> Callable[[str], int]:
    """Return a function giving a text's length in tokens, including the model's special tokens."""
    from fastembed import TextEmbedding  # imported here because it is slow to load
    from tokenizers import Tokenizer

    # A copy, so switching truncation off does not affect the model itself.
    tokenizer = Tokenizer.from_str(TextEmbedding(model_name).model.tokenizer.to_str())
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return lambda text: len(tokenizer.encode(text).ids)
