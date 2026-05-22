import httpx

from .config import API_KEY, BASE_URL


class BlackboxError(RuntimeError):
    pass


class BlackboxClient:
    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL):
        self.api_key = api_key or API_KEY
        if not self.api_key:
            raise BlackboxError("Set BLACKBOX_API_KEY in .env")
        self.base_url = base_url.rstrip("/")

    async def complete(self, model: str, messages: list[dict], **kwargs) -> dict:
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": model, "messages": messages, **kwargs},
            )
            if r.status_code != 200:
                raise BlackboxError(f"{model}: HTTP {r.status_code} — {r.text[:300]}")
            return r.json()

    async def text(
        self,
        model: str,
        prompt: str,
        system: str | None = None,
        **kwargs,
    ) -> tuple[str, dict]:
        msgs: list[dict] = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        data = await self.complete(model, msgs, **kwargs)
        content = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage", {})
        return content, usage
