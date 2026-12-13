import { render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";

import { AuthProvider } from "../auth/AuthContext";
import { server } from "../test/server";
import MyBookings from "./MyBookings";


beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());


describe("MyBookings", () => {
  it("shows Cancel only for bookings where can_cancel is true", async () => {
    localStorage.setItem("token", "test-token");
    server.use(
      http.options("http://127.0.0.1:8000/api/bookings/me", () =>
        new HttpResponse(null, {
          headers: {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "authorization",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
          },
        }),
      ),
      http.get("http://127.0.0.1:8000/api/bookings/me", () =>
        HttpResponse.json([
          {
            id: 1,
            event_name: "Cancelable Event",
            event_date: "2099-01-01T10:00:00Z",
            tickets: 2,
            total_price: 1000,
            status: "confirmed",
            can_cancel: true,
          },
          {
            id: 2,
            event_name: "Started Event",
            event_date: "2020-01-01T10:00:00Z",
            tickets: 1,
            total_price: 500,
            status: "confirmed",
            can_cancel: false,
          },
        ], {
          headers: { "Access-Control-Allow-Origin": "*" },
        }),
      ),
    );

    render(
      <AuthProvider>
        <MyBookings />
      </AuthProvider>,
    );

    await waitFor(() =>
      expect(screen.getByText("Cancelable Event")).toBeInTheDocument(),
    );
    expect(screen.getAllByRole("button", { name: "Cancel" })).toHaveLength(1);
  });
});
