from datetime import datetime
from typing import Annotated

from fastapi import Depends

from app.core.clock import Clock, get_clock
from app.main import app


def test_clock_dependency_override(client, frozen_clock):
    @app.get("/test/clock")
    def throwaway_clock_route(
        clock: Annotated[Clock, Depends(get_clock)],
    ) -> dict[str, datetime]:
        return {"now": clock.now()}

    try:
        response = client.get("/test/clock")
        assert response.status_code == 200
        returned_time = datetime.fromisoformat(
            response.json()["now"].replace("Z", "+00:00")
        )
        assert returned_time == frozen_clock.now()
    finally:
        app.router.routes[:] = [
            route
            for route in app.router.routes
            if getattr(route, "path", None) != "/test/clock"
        ]
