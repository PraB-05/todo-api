# Todo API with Automated Tests

A REST API for managing todos, built with **FastAPI** and **SQLite**, with an automated **pytest** suite covering validation, edge cases, and error handling.

## Features

- Create, read, update, and delete todos
- Filter todos by partial title and completion status
- Input validation for title, description, and due date
- Clear error responses (201, 200, 204, 400, 404, 422)

## Tech Stack

- Python, FastAPI, SQLite, Pydantic
- pytest and FastAPI `TestClient` for testing

## Project Structure

```
todo_api/
├── main.py           # API endpoints and validation
├── conftest.py       # Test fixture: fresh temporary database per test
├── test_todos.py     # Automated test cases
├── README.md
└── .gitignore
```

## Setup

```bash
python -m venv nenv
nenv\Scripts\activate
pip install fastapi uvicorn pytest httpx pytest-cov
```

## Run the API

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs to try every endpoint in the browser.

## Run the Tests

```bash
pytest -v
```

### Test Results

![Pytest results](images/pytest_v.png)

## Coverage

`main.py`: 99% (98 statements, 1 missed at line 148)

```bash
pytest --cov=main --cov-report=term-missing
```

### Coverage Result

![Pytest results](images/coverage.png)

## API Endpoints

| Method | Endpoint | Purpose | Success | Errors |
|---|---|---|---|---|
| POST | `/todos` | Create a todo | 201 | 422 |
| GET | `/todos` | List or filter todos | 200 | 422 |
| GET | `/todos/{id}` | Get one todo | 200 | 404, 422 |
| PATCH | `/todos/{id}` | Update fields | 200 | 400, 404, 422 |
| DELETE | `/todos/{id}` | Delete a todo | 204 | 404, 422 |

## What Is Tested

- **Create:** valid input, missing description, whitespace trimming, blank and missing titles, title at 200 and 201 characters, description at 1001 characters, missing and invalid due dates
- **Read:** empty list, creation order, get by ID, missing ID (404), invalid IDs (422), partial title search, `%` and `_` treated as literal text, filter by completion status
- **Update:** partial update changes only the given field, empty body (400), null title (422), invalid date (422), missing todo (404)
- **Delete:** removes the todo and confirms it is gone, missing todo (404)

## Test Types

- **Black box:** tests check inputs and outputs through the HTTP API without looking at the internal code
- **Positive and negative:** valid inputs tested alongside missing, blank, and invalid inputs
- **Integration (API level):** FastAPI routes and the SQLite database are tested together
- **Smoke:** a quick check that all main endpoints respond
- **Regression:** the full suite is re-run after every change

## Test Techniques

- **Equivalence partitioning:** valid and invalid input classes
- **Boundary value analysis:** title limit at 200 and 201 characters, description at 1001
- **Side-effect checking:** confirms a delete actually removed the record
- **Test isolation:** each test runs against its own temporary database

## Known Limitations

- No authentication or access control
- No concurrency testing
- No performance or load testing
- No PUT endpoint (only PATCH is implemented)

## Possible Next Steps

- Add authentication and role-based tests
- Add load testing with a tool such as Locust
- Add a CI pipeline that runs `pytest` on every push