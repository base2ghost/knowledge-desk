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

        # ============================================================
        # 1. GENERAL ENDPOINTS
        # ============================================================

        APITest(
            description='API Root',
            method=HTTP_Methods.GET,
            url=f'{api_url}/',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Health Check',
            method=HTTP_Methods.GET,
            url=f'{api_url}/health',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 2. NOTE CREATION
        # ============================================================

        APITest(
            description='Create First Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_201_CREATED,
            json={
                'title': 'Persistence Test',
                'content': 'This note must survive a server restart.',
            }
        ),

        APITest(
            description='Create Second Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_201_CREATED,
            json={
                'title': 'Sorting Test',
                'content': 'This is the second note.',
            }
        ),

        APITest(
            description='Create Third Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_201_CREATED,
            json={
                'title': 'Tag Relationship Test',
                'content': 'This is the third note.',
            }
        ),

        APITest(
            description='Retrieve Newly Created Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 3. NOTE COLLECTION
        # ============================================================

        APITest(
            description='Retrieve All Notes',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Retrieve Notes Without Tags Uses Legacy Response Format',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?include_tags=false',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Retrieve Notes With Tags Enabled',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?include_tags=true',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 4. NOTE SORTING — CREATED AT
        # ============================================================

        APITest(
            description='Sort Notes By Creation Date Ascending',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=created_at&order=asc',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Sort Notes By Creation Date Descending',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=created_at&order=desc',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 5. NOTE SORTING — UPDATED AT
        # ============================================================

        APITest(
            description='Sort Notes By Update Date Ascending',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=updated_at&order=asc',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Sort Notes By Update Date Descending',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=updated_at&order=desc',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Reject Unsupported Sort Field',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=title',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT
        ),

        APITest(
            description='Reject Unsupported Sort Order',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?order=random',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT
        ),

        APITest(
            description='Accept Uppercase Sort Order',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?order=DESC',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 6. TAG CREATION AND ASSIGNMENT
        # ============================================================

        APITest(
            description='Assign First Tag To First Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            json={
                'name': 'Python',
            }
        ),

        APITest(
            description='Assign Existing Tag To Second Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/2/tags',
            expected_status=status.HTTP_200_OK,
            json={
                'name': 'Python',
            }
        ),

        APITest(
            description='Create Second Tag With Whitespace Around Name',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/3/tags',
            expected_status=status.HTTP_200_OK,
            json={
                'name': '  JavaScript  ',
            }
        ),

        APITest(
            description='Retrieve First Note Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Retrieve Second Note Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/2/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Retrieve Third Note Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/3/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Retrieve All Tags',
            method=HTTP_Methods.GET,
            url=f'{api_url}/tags',
            expected_status=status.HTTP_200_OK,
        ),

        # ============================================================
        # 7. TAG VALIDATION AND DUPLICATE HANDLING
        # ============================================================

        APITest(
            description='Reject Empty Tag Name',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'name': '',
            },
        ),

        APITest(
            description='Reject Whitespace-Only Tag Name',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'name': '   ',
            }
        ),

        APITest(
            description='Reject Tag Name Exceeding Maximum Length',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'name': 'A' * 51,
            }
        ),

        APITest(
            description='Reject Tag Assignment To Missing Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/999999/tags',
            expected_status=status.HTTP_404_NOT_FOUND,
            json={
                'name': 'Orphan',
            }
        ),

        APITest(
            description='Reject Tag Retrieval For Missing Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/999999/tags',
            expected_status=status.HTTP_404_NOT_FOUND
        ),

        APITest(
            description='Assign Existing Tag Again To Same Note',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK,
            json={
                'name': 'Python',
            }
        ),

        APITest(
            description='Verify Duplicate Assignment Does Not Duplicate Relationship',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 8. TAG RELATIONSHIP REMOVAL
        # ============================================================

        APITest(
            description='Remove Tag From First Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/1/tags/1',
            expected_status=status.HTTP_204_NO_CONTENT,
        ),

        APITest(
            description='Verify Tag Was Removed From First Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Shared Tag Remains Assigned To Second Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/2/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Reject Removal Of Nonexistent Tag Relationship',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/1/tags/999999',
            expected_status=status.HTTP_404_NOT_FOUND
        ),

        # ============================================================
        # 9. PERSISTENCE
        # ============================================================

        APITest(
            description='Retrieve First Note After Server Restart',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            restart_server=True
        ),

        APITest(
            description='Retrieve Tags After Server Restart',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/2/tags',
            expected_status=status.HTTP_200_OK
        ),

        # ============================================================
        # 10. NOTE UPDATE
        # ============================================================

        APITest(
            description='Update First Note',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK,
            json={
                'title': 'Updated Note',
                'content': 'The note was successfully updated.',
            }
        ),

        APITest(
            description='Verify Updated Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Updating Note Does Not Change Its Creation Date Ordering',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=created_at&order=asc',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Updating Note Changes Its Update Date Ordering',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?sort_by=updated_at&order=desc',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Reject Update With Missing Note Title',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'content': 'Missing title.',
            },
        ),

        APITest(
            description='Reject Update With Missing Note Content',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'title': 'Missing content',
            },
        ),

        # ============================================================
        # 11. NOTE ERROR HANDLING
        # ============================================================

        APITest(
            description='Retrieve Nonexistent Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/999999',
            expected_status=status.HTTP_404_NOT_FOUND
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
        ),

        APITest(
            description='Reject Note Creation Without Title',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'content': 'Missing title.',
            },
        ),

        APITest(
            description='Reject Note Creation Without Content',
            method=HTTP_Methods.POST,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'title': 'Missing content',
            },
        ),

        # ============================================================
        # 11.1. INVALID PATH AND QUERY PARAMETERS
        # ============================================================

        APITest(
            description='Reject Non-Integer Note ID During Retrieval',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/not-an-integer',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
        ),

        APITest(
            description='Reject Non-Integer Note ID During Update',
            method=HTTP_Methods.PUT,
            url=f'{api_url}/notes/not-an-integer',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            json={
                'title': 'Invalid ID Test',
                'content': 'This request must be rejected.',
            },
        ),

        APITest(
            description='Reject Non-Integer Note ID During Deletion',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/not-an-integer',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
        ),

        APITest(
            description='Reject Non-Integer Note ID During Tag Retrieval',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/not-an-integer/tags',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
        ),

        APITest(
            description='Reject Non-Integer Tag ID During Global Deletion',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/tags/not-an-integer',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
        ),

        APITest(
            description='Reject Invalid Include Tags Query Parameter',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes?include_tags=not-a-boolean',
            expected_status=status.HTTP_422_UNPROCESSABLE_CONTENT,
        ),

        # ============================================================
        # 12. GLOBAL TAG DELETION
        # ============================================================

        APITest(
            description='Delete Shared Python Tag Globally',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/tags/1',
            expected_status=status.HTTP_204_NO_CONTENT,
        ),

        APITest(
            description='Verify Global Tag Deletion From First Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Global Tag Deletion From Second Note',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/2/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Other Tags Remain After Global Deletion',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/3/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Reject Deletion Of Nonexistent Global Tag',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/tags/999999',
            expected_status=status.HTTP_404_NOT_FOUND
        ),

        # ============================================================
        # 13. NOTE DELETION AND RELATIONSHIP CLEANUP
        # ============================================================

        APITest(
            description='Delete Third Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/3',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Deleting Note Does Not Delete Its Global Tag',
            method=HTTP_Methods.GET,
            url=f'{api_url}/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Deleted Note Is Not Retrievable',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/3',
            expected_status=status.HTTP_404_NOT_FOUND
        ),

        APITest(
            description='Delete Remaining Global JavaScript Tag',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/tags/2',
            expected_status=status.HTTP_204_NO_CONTENT,
        ),

        APITest(
            description='Verify All Tags Were Deleted',
            method=HTTP_Methods.GET,
            url=f'{api_url}/tags',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Delete First Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Delete Second Note',
            method=HTTP_Methods.DELETE,
            url=f'{api_url}/notes/2',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify First Note Was Deleted',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/1',
            expected_status=status.HTTP_404_NOT_FOUND,
        ),

        APITest(
            description='Verify Second Note Was Deleted',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes/2',
            expected_status=status.HTTP_404_NOT_FOUND,
        ),

        APITest(
            description='Verify Empty Notes Collection',
            method=HTTP_Methods.GET,
            url=f'{api_url}/notes',
            expected_status=status.HTTP_200_OK
        ),

        APITest(
            description='Verify Empty Tags Collection',
            method=HTTP_Methods.GET,
            url=f'{api_url}/tags',
            expected_status=status.HTTP_200_OK
        ),

    ]
)