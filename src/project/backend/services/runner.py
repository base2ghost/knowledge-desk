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
                    f"### Test __{color_markdown('Succssful!', COLORS.GREEN) if OK else color_markdown('Failed!', COLORS.RED)}__\n"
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

    total_tests_number = len(results)
    passed_number = sum(result['passed'] for result in results)
    total_tests = str(total_tests_number)
    if total_tests_number == passed_number:
        total_tests = color_markdown(total_tests, COLORS.GREEN)
    else:
        total_tests = color_markdown(str(total_tests_number), COLORS.YELLOW)

    passed = str(passed_number)
    if passed_number == total_tests_number:
        passed = color_markdown(passed, COLORS.GREEN)
    else:
        passed = color_markdown(str(passed_number), COLORS.YELLOW)
    
    failed_number = total_tests_number - passed_number
    failed = str(failed_number)
    if failed_number:
        failed = color_markdown(failed, COLORS.RED)

    display(Markdown(
        f"# {test_suite.description}\n\n"
        f"*Test Stats:*\n"
        f"- *Total: {total_tests}*\n"
        f"- *Passed: {passed}*\n"
        f"- *Failed: {failed}*"
    ))

    display(Markdown(
        f"## Test Results:"
    ))

    for result in results:

        display(Markdown(
            collapsible_test_result(result)
        ))


    if failed_number:

        failure_details = []

        for result in results:

            if result['passed']:
                continue

            details = [
                f"Test: {result['description']}",
                f"Method: {result.get('method', 'N/A')}",
                f"URL: {result.get('url', 'N/A')}",
            ]

            if "error" in result:
                details.append(
                    f"{color_markdown('Exception', COLORS.RED)}: {result['error']}"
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

        more = failed_number > 1
        raise RuntimeError(
            (
                f"{failed_number} API test{'(s)' if more else ''} failed {f'out of {len(results)}' if more else ''}.\n\n" + "\n\n".join(failure_details),
                COLORS.RED
            )
        )

    # print("All API integration tests passed successfully.")


    display(Markdown(
        "## API integration tests passed "
        + color_markdown("successfully.", COLORS.GREEN)
    ))

class COLORS:
    GREEN = 'lime'
    RED = 'red'
    YELLOW = '#edb305'

def collapsible_test_result(result: dict) -> str:

    icon = "✅" if result['passed'] else "❌"

    description = result['description']

    response = dumps(
        result,
        indent=4,
        ensure_ascii=False,
    )

    return (
        f'<details>\n'
        f'<summary>{icon} {description}</summary>\n\n'
        f'```json\n'
        f'{response}\n'
        f'```\n\n'
        f'</details>'
    )

def color_markdown(txt: str, color: str):
    return f'<span style="color: {color};">' + txt + '</span>'