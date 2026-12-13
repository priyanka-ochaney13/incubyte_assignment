import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router-dom";
import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";

import { AuthProvider } from "../auth/AuthContext";
import { server } from "../test/server";
import Login from "./Login";


beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());


describe("Login", () => {
  it("shows an error when login fails", async () => {
    server.use(
      http.options("http://127.0.0.1:8000/api/auth/login", () =>
        new HttpResponse(null, {
          headers: {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "content-type",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
          },
        }),
      ),
      http.post("http://127.0.0.1:8000/api/auth/login", () =>
        HttpResponse.json(
          { detail: "Invalid email or password" },
          {
            status: 401,
            headers: { "Access-Control-Allow-Origin": "*" },
          },
        ),
      ),
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <Login />
        </AuthProvider>
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "user@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "wrong-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Login" }));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Invalid email or password",
      ),
    );
  });
});
