# Smart Habit Tracker API

A RESTful backend service for tracking daily habits, organizing routines, and viewing progress statistics.

## Features

1. **Manage Habits**: Create, read, update, and delete habits (boolean, numeric, or composite types)
2. **Organize Routines**: Group habits into composite routines (e.g., "Morning Routine" with sub-habits)
3. **Track Progress**: Record daily completions and measurements
4. **View Statistics**: Get totals, streaks, and averages for any habit
5. **Composite Habits**: Parent habits that complete only when all children are complete

## Architecture

The project follows a clean, layered architecture:

```text
habit_tracker/
  - domain/          Core entities (Habit, HabitLog, HabitType)
  - repositories/    Data access layer (abstract + in-memory implementations)
  - services/        Business logic (HabitService, statistics calculators)
  - api.py           REST endpoints (FastAPI)
  - api_schemas.py   Request/response schemas (Pydantic)

tests/
  - domain/          Domain model tests
  - repositories/    Repository implementation tests
  - services/        Business logic tests
  - api/             API integration tests
```

## How to Run

1. Install dependencies:

   ```bash
   cd nsadg22
   pip install .[dev]
   ```

2. Start the server:

   ```bash
   uvicorn main:app --reload
   ```

3. Visit the interactive API docs:

   `http://127.0.0.1:8000/docs`

## Testing

Run all tests (57 tests):

```bash
pytest
```

Test Coverage:

- Domain models and enums (8 tests)
- Repository operations and date filtering (19 tests)
- Business logic and composite habits (15 tests)
- API endpoints and error handling (15 tests)

Run tests with verbose output:

```bash
pytest -v
```

Run specific test layer:

```bash
pytest tests/domain/           # Domain tests only
pytest tests/repositories/     # Repository tests only
pytest tests/services/         # Service tests only
pytest tests/api/              # API tests only
```

## Code Quality

1. Static type checking (mypy):

   ```bash
   mypy .
   ```

   Configuration is defined in `pyproject.toml`.

2. Linting and formatting (Ruff):

   Check for issues:

   ```bash
   ruff check .
   ```

   Auto-fix issues:

   ```bash
   ruff check --fix .
   ```

   Format code:

   ```bash
   ruff format .
   ```

## API Endpoints

- `POST /habits` Create a new habit
- `GET /habits` List all habits
- `GET /habits/{id}` Get a specific habit
- `PUT /habits/{id}` Update a habit
- `DELETE /habits/{id}` Delete a habit
- `POST /habits/{id}/subhabits` Add a sub-habit to a composite habit
- `POST /habits/{id}/logs` Record progress for a habit
- `GET /habits/{id}/logs` List logs for a habit (with optional date filtering)
- `GET /habits/{id}/stats` Get statistics (total, streak, average)

## Habit Types

1. **Boolean**: Done/not done (e.g., "Meditate", "Drink water")
2. **Numeric**: Measurable values (e.g., "Run 5km", "Read 20 pages")
3. **Composite**: Parent habits completed when all children are done (e.g., "Morning Routine")

## Project Details

- **Framework**: FastAPI
- **Storage**: In-memory (easily replaceable with database)
- **Validation**: Pydantic schemas
- **Testing**: pytest (57 comprehensive tests)
- **Type Checking**: mypy
- **Linting**: Ruff
- **Design Patterns**: Repository, Strategy, Dependency Injection
