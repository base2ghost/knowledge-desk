from pathlib import Path
from fastapi import status

from project.backend.services.tests.classes import APITest, TestSuite


IP = '127.0.0.1'
PORT = 8000

base_url = f'http://{IP}:{PORT}'
api_docs_url = base_url + '/docs'
api_url_prefix = '/api/v1'
api_url = base_url + api_url_prefix

DATABASE_PATH = (
    Path(__file__).resolve().parents[1]
    / 'database'
        / 'data'
            / 'knowledge_desk.db'
)

class HTTP_Methods:
    GET = 'GET'
    POST = 'POST'
    PUT = 'PUT'
    DELETE = 'DELETE'


test_suite = TestSuite(
    description='Knowledge Desk — API Integration Tests',
    tests=[

        # General endpoints

        APITest(
            description='API Root',
            method=HTTP_Methods.GET,
            url=f'{api_url}/',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'status': 200,
                'application': 'knowledge-desk',
            },
        ),

        APITest(
            description='Health Check',
            method=HTTP_Methods.GET,
            url=f'{api_url}/health',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'status': 200,
                'application': 'knowledge-desk',
            },
        ),

        # Create

        APITest(
            description='Create Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_201_CREATED,
            expected_response={
                'id': 1,
                'title': 'Persistence Test',
                'content': 'This note must survive a server restart.',
            },
            json={
                'title': 'Persistence Test',
                'content': 'This note must survive a server restart.',
            },
        ),

        # Tags

        APITest(
            description='Assign Tag To Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'id': 1,
                'name': 'Python',
            },
            json={
                'name': 'Python',
            },
        ),

        APITest(
            description='Retrieve Note Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            expected_response=[
                {
                    'id': 1,
                    'name': 'Python',
                }
            ],
        ),

        APITest(
            description='Retrieve All Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/tags',
            expected_status=status.HTTP_200_OK,
            expected_response=[
                {
                    'id': 1,
                    'name': 'Python',
                }
            ],
        ),

        APITest(
            description='Reject Tag Assignment To Missing Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/999999/tags',
            expected_status=status.HTTP_404_NOT_FOUND,
            expected_response={
                'detail': 'Note not found',
            },
            json={
                'name': 'Orphan',
            },
        ),

        APITest(
            description='Reject Empty Tag Name',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'name': '   ',
            },
        ),

        APITest(
            description='Assign Existing Tag Again',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'id': 1,
                'name': 'Python',
            },
            json={
                'name': 'Python',
            },
        ),

        APITest(
            description='Remove Tag From Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/1/tags/1',
            expected_status=status.HTTP_204_NO_CONTENT,
        ),

        APITest(
            description='Verify Tag Was Removed From Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            expected_response=[],
        ),

        # Persistence

        APITest(
            description='Retrieve Note After Server Restart',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'id': 1,
                'title': 'Persistence Test',
                'content': 'This note must survive a server restart.',
            },
            restart_server=True,
        ),

        # Read

        APITest(
            description='Retrieve All Notes',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_200_OK,
            expected_response=[
                {
                    'id': 1,
                    'title': 'Persistence Test',
                    'content': 'This note must survive a server restart.',
                }
            ],
        ),

        APITest(
            description='Retrieve Note By ID',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'id': 1,
                'title': 'Persistence Test',
            },
        ),

        # Update

        APITest(
            description='Update Note',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'id': 1,
                'title': 'Updated Note',
                'content': 'The note was successfully updated.',
            },
            json={
                'title': 'Updated Note',
                'content': 'The note was successfully updated.',
            },
        ),

        APITest(
            description='Verify Updated Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'title': 'Updated Note',
                'content': 'The note was successfully updated.',
            },
        ),

        # Error handling

        APITest(
            description='Retrieve Nonexistent Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/999999',
            expected_status=status.HTTP_404_NOT_FOUND,
            expected_response={
                'detail': 'Note not found',
            },
        ),

        APITest(
            description='Update Nonexistent Note',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/999999',
            expected_status=status.HTTP_404_NOT_FOUND,
            json={
                'title': 'Missing',
                'content': 'This note does not exist.',
            },
        ),

        APITest(
            description='Delete Nonexistent Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/999999',
            expected_status=status.HTTP_404_NOT_FOUND,
            json={},
        ),

        APITest(
            description='Reject Invalid Note Input',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'title': 'Missing content',
            },
        ),

        # Delete

        APITest(
            description='Delete Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            expected_response={
                'message': 'Note deleted successfully',
            },
        ),

        APITest(
            description='Verify Deleted Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_404_NOT_FOUND,
            expected_response={
                'detail': 'Note not found',
            },
        ),

        APITest(
            description='Verify Empty Notes Collection',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_200_OK,
            expected_response=[],
        ),

    ],
)