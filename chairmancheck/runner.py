import asyncio
import re
from dataclasses import dataclass
from pathlib import Path

from .api import BlackboxClient
from .config import DEFAULT_CANDIDATES

SYSTEM = """You are a focused Python engineer. The user will give you a buggy file and a spec.
Return ONLY the corrected file contents, wrapped in a single fenced ```python``` code block.
Do not include explanations. Do not change the public API of the module.
Keep the diff minimal but fix all bugs described in the spec."""

USER_TEMPLATE = """## Spec

{spec}

## Buggy file: {filename}

```python
{source}
```

Return the corrected file as a single ```python ... ``` block."""

_FENCE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL)


@dataclass
class Candidate:
    model: str
    code: str
    tokens: int
    error: str | None = None


def _extract_code(text: str) -> str:
    m = _FENCE.search(text)
    return m.group(1).strip() if m else text.strip()


async def _one(
    client: BlackboxClient, model: str, spec: str, filename: str, source: str
) -> Candidate:
    try:
        text, usage = await client.text(
            model=model,
            system=SYSTEM,
            prompt=USER_TEMPLATE.format(spec=spec, filename=filename, source=source),
            temperature=0.2,
            max_tokens=4096,
        )
        return Candidate(
            model=model,
            code=_extract_code(text),
            tokens=int(usage.get("total_tokens", 0) or 0),
        )
    except Exception as e:
        return Candidate(model=model, code="", tokens=0, error=str(e))


async def run_candidates(
    spec: str,
    source_path: Path,
    models: list[str] | None = None,
) -> list[Candidate]:
    models = models or DEFAULT_CANDIDATES
    client = BlackboxClient()
    source = source_path.read_text()
    tasks = [_one(client, m, spec, source_path.name, source) for m in models]
    return await asyncio.gather(*tasks)
