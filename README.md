# Event Ticket Booking System

A full-stack event ticket booking application with a FastAPI backend and a React frontend. Users can browse and search events, book tickets, and manage their bookings; admins can create, update, and delete events and manage seat capacity.

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite
- **Auth:** JWT (via PyJWT), bcrypt password hashing
- **Testing:** pytest, pytest-cov
- **Frontend:** React, Tailwind CSS

## Project Structure

```text
backend/
  app/
    main.py
    core/            config, database engine, clock abstraction, security (JWT/bcrypt)
    domain/          pure business rules (ticket validation, event timing, pricing) and errors
    models/          SQLAlchemy models: User, Event, Booking
    schemas/         Pydantic request/response schemas
    repositories/    query helpers (e.g. event search/listing)
    services/        business logic layer (auth, event, booking services)
    api/
      deps.py        auth dependencies (get_current_user, require_admin)
      routes/        FastAPI route handlers
  scripts/
    seed_admin.py    creates the first admin user from environment variables
  tests/
    unit/            domain rules, security, clock, DB constraint tests
    integration/     endpoint tests (auth, events, search, booking, cancellation)
```

## Setup and Running Locally

### Backend

1. Navigate to the backend folder:
   ```powershell
   cd backend
   ```

2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate         # Windows
   source venv/bin/activate    # macOS/Linux
   ```

3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

4. Run the development server:
   ```powershell
   uvicorn app.main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000`.

5. (Optional) Seed an admin user:
   ```bash
   ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD=yourpassword python scripts/seed_admin.py
   ```
   On Windows PowerShell:
   ```powershell
   $env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="yourpassword"; python scripts/seed_admin.py
   ```

   Seed data created:
   ```text
   Admin login:  admin@example.com / AdminPass123
   User login:   priya@example.com / UserPass123
   User login:   rahul@example.com / UserPass123
   ```

6. Run the test suite:
   ```bash
   pytest --cov=app --cov-report=term-missing tests/
   ```

### Frontend

1. Navigate to the frontend folder:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```
   The frontend is available at [http://localhost:5173](http://localhost:5173).

4. Run the Vitest suite:
   ```bash
   npm run test
   ```

## API Overview

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/auth/register` | Register a new user | None |
| POST | `/api/auth/login` | Log in, returns JWT | None |
| GET | `/api/events` | List upcoming active events | Required |
| GET | `/api/events/search` | Search events by filters | Required |
| POST | `/api/events` | Create an event | Admin |
| PUT | `/api/events/:id` | Update an event | Admin |
| DELETE | `/api/events/:id` | Soft-delete an event | Admin |
| POST | `/api/events/:id/add-seats` | Add seats to an event | Admin |
| POST | `/api/bookings` | Book tickets for an event | Required |
| GET | `/api/bookings/me` | View own bookings | Required |
| DELETE | `/api/bookings/:id` | Cancel a booking | Required |

## Key Design Decisions

- **Soft deletes for events:** deleting an event sets `deleted_at` rather than removing the row, so existing bookings remain valid references. The event's code stays reserved and cannot be reused.
- **Atomic seat updates:** booking and add-seats operations use a single conditional `UPDATE ... WHERE seats_available >= :n`, checked by row count, in the same transaction as the related insert/update. This prevents overbooking races without needing application-level locking.
- **Concurrency testing approach:** rather than a threaded test (which can be flaky), the critical race condition is proven deterministically — one session reads a stale seat count, a second session books first, and the first session's conditional update is asserted to affect zero rows. This is a correctness-preserving choice over a flakier simulation of real concurrency.
- **Role is always read from the database**, never trusted from the JWT payload, so a user's role change takes effect immediately on their next request without needing to reissue a token.
- **Clock is injected** (`get_clock` dependency) rather than calling `datetime.now()` directly, making all time-dependent business rules (event start checks, token expiry) deterministically testable via a frozen clock fixture.
- **DB-level constraints as a backstop:** CHECK constraints (seat/price ranges, booking status/cancelled_at consistency) and foreign keys are enforced directly in SQLite, independent of application validation, and tested with raw inserts that bypass the service layer.

## My AI Usage

**Tools used:** Claude (claude.ai) and GitHub Copilot (Copilot Fusion, in VS Code).

Public link to the Claude conversation: https://claude.ai/share/304b3660-7b98-42ec-ab1d-b7fce54e1044

**How I used them:**
- Used Claude to plan the architecture, review my database schema, and lay out the TDD build order before writing any code, and to work through edge cases in the booking/cancellation business rules (soft-delete + event code reuse, concurrency testing strategy, per-booking ticket caps) that weren't fully specified in the assignment.
- Used GitHub Copilot (Copilot Fusion) to generate Red tests from natural-language prompts following the TDD plan, and some Green implementation code, which I then reviewed, corrected, and wired together myself.
- Wrote the password hashing, JWT, and auth dependency code myself rather than generating it, since I wanted to understand that part directly.
- Iterated with Claude on failing test output throughout the build. Several real bugs were found and fixed this way: a circular import between SQLAlchemy models, a naive/aware datetime comparison bug in the `has_started` domain rule, status code mismatches between my implementation and my own tests (e.g. started-event rejection returning 409 instead of the 422 my tests expected), and a logical bug in one of my own test assertions (the `can_cancel` flag test asserted `False` for both the cancelled and not-cancelled cases) that I corrected in the test rather than weakening the implementation to match it.
- Pushed back on a few AI-suggested defaults rather than accepting them outright — for example, an initial per-booking ticket cap of 10 that actually contradicted the assignment's stated rule (tickets must only be ≤ seats available), which I corrected to not add an arbitrary restriction the spec didn't ask for.

**Reflection:**

Using AI for planning and architecture review before writing code, rather than asking it to generate a whole feature at once, meant most of the actual coding decisions stayed mine. The most valuable part of the workflow was pasting raw pytest failures back and getting a specific diagnosis rather than a vague suggestion; several bugs (the circular import, the datetime comparison) would have taken me much longer to track down alone. It also made me more careful about *why* a test or constant existed rather than blindly accepting it — catching the ticket cap issue, and later catching that one of my own tests had a logical bug rather than assuming my code was wrong, came from treating AI suggestions as claims to verify rather than answers to trust.

All AI chat history for this assessment is saved in the `prompts/` folder at the repository root, as full session exports/pastes, unedited.

## Test Report

Run with:

```bash
pytest --cov=app --cov-report=term-missing tests/
```

**Result:** 164 tests passed in 22.54 seconds, with 2 Pydantic deprecation warnings.

| Area | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `app/api/deps.py` | 21 | 0 | 100% |
| `app/api/routes/auth.py` | 26 | 1 | 96% |
| `app/api/routes/bookings.py` | 17 | 0 | 100% |
| `app/api/routes/events.py` | 28 | 0 | 100% |
| `app/core/clock.py` | 9 | 0 | 100% |
| `app/core/config.py` | 7 | 0 | 100% |
| `app/core/database.py` | 19 | 4 | 79% |
| `app/core/security.py` | 23 | 1 | 96% |
| `app/domain/errors.py` | 2 | 0 | 100% |
| `app/domain/rules.py` | 17 | 0 | 100% |
| `app/main.py` | 15 | 0 | 100% |
| `app/models/__init__.py` | 4 | 0 | 100% |
| `app/models/booking.py` | 17 | 0 | 100% |
| `app/models/event.py` | 21 | 0 | 100% |
| `app/models/user.py` | 15 | 0 | 100% |
| `app/repositories/event_repo.py` | 31 | 0 | 100% |
| `app/schemas/auth.py` | 33 | 1 | 97% |
| `app/schemas/booking.py` | 11 | 0 | 100% |
| `app/schemas/event.py` | 42 | 0 | 100% |
| `app/services/auth_service.py` | 26 | 0 | 100% |
| `app/services/booking_service.py` | 59 | 2 | 97% |
| `app/services/event_service.py` | 82 | 2 | 98% |
| **Overall** | **525** | **11** | **98%** |

The uncovered lines in `app/core/database.py` are connection-setup branches not exercised by the test fixtures, which use isolated engines per test instead of the app's default engine. The remaining misses are minor edge branches.

## Frontend

Built with React, Tailwind CSS, and react-router-dom. It includes Login and Register pages, an Events page with search/filtering, My Bookings, and an Admin area for creating, updating, deleting events and adding seats. A handful of component tests cover key flows with Vitest, React Testing Library, and MSW.

## Screenshots

### Application

|  |  |
|---|---|
| ![Application overview](screenshots/image.png) | ![Event listing](screenshots/image-12.png) |
| ![Event details](screenshots/image-1.png) | ![Booking limit](screenshots/image-2.png) |

The booking limit disables the button because the event's available seat count is 50.

|  |  |
|---|---|
| ![Application view](screenshots/image-3.png) | ![Application view](screenshots/image-4.png) |
| ![Application view](screenshots/image-5.png) | ![Application view](screenshots/image-6.png) |
| ![Admin view](screenshots/image-7.png) | ![Adding seats](screenshots/image-8.png) |
| ![Updated event](screenshots/image-9.png) | ![Adding an event](screenshots/image-10.png) |
| ![Booking update](screenshots/image-11.png) | ![Invalid login](screenshots/image-13.png) |
| ![Event code already in use](screenshots/image-14.png) |  |

### Database

|  |  |
|---|---|
| ![Database view](screenshots/image-15.png) | ![Database view](screenshots/image-16.png) |
| ![Database view](screenshots/image-17.png) |  |