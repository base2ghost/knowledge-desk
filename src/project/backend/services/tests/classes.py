from typing import Any
from httpx import AsyncClient


class APITest:
    """Represent and execute one HTTP request against the API."""

    def __init__(
        self,
        method: str,
        url: str,
        description: str,
        timeout: float = 10.0,
        expected_status: int = 200,
        expected_response: Any = None,
        restart_server: bool = False,
        **request_kwargs: Any,
    ) -> None:
        self.method = method.upper()
        self.url = url
        self.description = description
        self.timeout = timeout
        self.expected_status = expected_status
        self.expected_response = expected_response
        self.restart_server = restart_server
        self.request_kwargs = request_kwargs

    async def execute(self, client: AsyncClient) -> dict[str, Any]:

        try:
            response = await client.request(
                self.method,
                self.url,
                timeout=self.timeout,
                **self.request_kwargs,
            )

            try:
                response_body = response.json()
            except ValueError:
                response_body = response.text

            checks = {
                "status_code": response.status_code == self.expected_status,
                "response_body": self.check_response(response_body),
            }

            return {
                "description": self.description,
                "method": self.method,
                "url": self.url,
                "expected_status": self.expected_status,
                "actual_status": response.status_code,
                "response": response_body,
                "checks": checks,
                "passed": all(checks.values()),
            }

        except Exception as error:

            return {
                "description": self.description,
                "method": self.method,
                "url": self.url,
                "error": str(error),
                "checks": {},
                "passed": False,
            }

    def check_response(self, actual: Any) -> bool:

        if self.expected_response is None:
            return True

        if isinstance(self.expected_response, dict):

            return (
                isinstance(actual, dict)
                and all(
                    actual.get(key) == value
                    for key, value in self.expected_response.items()
                )
            )

        return actual == self.expected_response


class TestSuite:
    """Run API tests sequentially and support server restarts."""

    def __init__(
        self,
        tests: list[APITest],
        description: str = "",
    ) -> None:
        self.tests = tests
        self.description = description

    async def run(self, server) -> list[dict[str, Any]]:

        from httpx import AsyncClient

        results = []
        client = AsyncClient(follow_redirects=True)

        try:

            for test in self.tests:

                if test.restart_server:

                    await client.aclose()

                    server.stop()
                    server.start()

                    client = AsyncClient(follow_redirects=True)

                results.append(await test.execute(client))

        finally:
            await client.aclose()

        return results