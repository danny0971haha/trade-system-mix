from __future__ import annotations

import hashlib
import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


class DiscordWebhookAdapter:
    def send(self, webhook_url: str, message: str) -> tuple[bool, str]:
        payload = json.dumps({"content": message}).encode("utf-8")
        request = Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request) as response:
                if 200 <= response.status < 300:
                    return True, ""
                return False, f"Unexpected status: {response.status}"
        except HTTPError as exc:
            return False, f"HTTP {exc.code}: {exc.reason}"
        except URLError as exc:
            return False, str(exc.reason)

    @staticmethod
    def hash_webhook_url(url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()[:64]
