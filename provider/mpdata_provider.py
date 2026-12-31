from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from mpdata import ApiError

from tools._answers import open_client, reason


class MPDataProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            with open_client("wb", credentials) as client:
                client.categories()
        except ApiError as error:
            raise ToolProviderCredentialValidationError(reason(error)) from error
