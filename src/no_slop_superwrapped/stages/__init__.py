"""Pipeline stages. Each is `run(input_model, ctx) -> output_model`."""

from . import assemble, enhance, generate, ideate

ORDER = ["enhance", "ideate", "generate", "assemble"]

__all__ = ["ORDER", "assemble", "enhance", "generate", "ideate"]
