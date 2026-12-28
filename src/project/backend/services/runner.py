from tempfile import TemporaryDirectory
from pathlib import Path
from json import dumps
from webbrowser import open as open_browser

from IPython.display import Markdown, display

from project.backend.api import APIServer
from project.backend.config import settings
from project.backend.services.tests.classes import TestSuite


async def run_project(
    auto_test_mode: bool = False,
    test_suite: TestSuite = settings.test_suite,
) -> None:

    api_server = APIServer()

    if auto_test_mode:

        from project.backend.database import database
        import pytest

        original_database_path = database.DATABASE_PATH

        with TemporaryDirectory() as temporary_directory:

            database.DATABASE_PATH = (
                Path(temporary_directory) / "test.db"
            )

            OK = None
            try:
                await run_tests(api_server, test_suite)

                display(Markdown(
                    "### Testing database health now..."
                ))

                test_directory = (
                    Path(__file__).parent / "tests" / "database"
                )

                pytest_result = pytest.main([
                    "-v",
                    str(test_directory),
                ])

                OK = pytest_result == pytest.ExitCode.OK
                if not OK:
                    raise RuntimeError(
                        f"Database tests failed: {pytest_result}"
                    )

            finally:
                database.DATABASE_PATH = original_database_path

                display(Markdown(
                    f"### Test __{'Succssful' if OK else 'Failed'}!__\n"
                    "## API & Database Testing Sequence Finished ."
                ))

    else:

        api_server.start()

        print(
            f'TIP: visit "{settings.base_url}/docs" '
            "for API documentation."
        )
        
        print('Opening browser...')
        open_browser(settings.base_url)
        print('Opened browser.')

        input("Hit enter when you're done...")
    
    # finally stop the server
    api_server.stop()


async def run_tests(
    api_server: APIServer,
    test_suite: TestSuite,
) -> None:

    api_server.start()

    results = await test_suite.run(api_server)

    passed = sum(result["passed"] for result in results)
    failed = len(results) - passed

    display(Markdown(
        f"# {test_suite.description}\n\n"
        f"*Test Stats:*\n"
        f"- *Total: {len(results)}*\n"
        f"- *Passed: {passed}*\n"
        f"- *Failed: {failed}*"
    ))

    display(Markdown(
        f"## Test Results:"
    ))

    for result in results:

        icon = "PASS" if result["passed"] else "FAIL"

        display(Markdown(
            f"### [{icon}] {result['description']}:"
            # f"### {result['description']}"
        ))

        display(Markdown(
            "```json\n"
            + dumps(result, indent=4, ensure_ascii=False)
            + "\n```"
        ))


    if failed:

        failure_details = []

        for result in results:

            if result["passed"]:
                continue

            details = [
                f"Test: {result['description']}",
                f"Method: {result.get('method', 'N/A')}",
                f"URL: {result.get('url', 'N/A')}",
            ]

            if "error" in result:
                details.append(
                    f"Exception: {result['error']}"
                )

            if "actual_status" in result:
                details.append(
                    f"Expected status: {result['expected_status']}"
                )
                details.append(
                    f"Actual status: {result['actual_status']}"
                )

            if "response" in result:
                details.append(
                    f"Response: {dumps(result['response'], indent=4, ensure_ascii=False)}"
                )

            if "checks" in result:
                details.append(
                    f"Checks: {dumps(result['checks'], indent=4)}"
                )

            failure_details.append(
                "\n".join(details)
            )

        more = failed > 1
        raise RuntimeError(
            f"{failed} API test{'(s)' if more else ''} failed {f'out of {len(results)}' if more else ''}.\n\n"
            + "\n\n".join(failure_details)
        )

    # print("All API integration tests passed successfully.")


    display(Markdown(
        "## API integration tests passed successfully."
    ))