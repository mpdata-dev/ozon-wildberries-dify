from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from mpdata import ApiError, Client


class MPDataProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            with Client("wb", api_key=credentials.get("api_key"), timeout=30) as client:
                client.categories()
        except ApiError as error:
            raise ToolProviderCredentialValidationError(str(error)) from error
