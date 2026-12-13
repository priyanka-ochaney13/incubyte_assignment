import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import EventCard from "./EventCard";


describe("EventCard", () => {
  it("disables the Book button when the event is sold out", () => {
    render(
      <EventCard
        event={{
          id: 1,
          name: "Sold Out Event",
          venue: "Main Hall",
          category: "conference",
          event_date: "2099-01-01T10:00:00Z",
          ticket_price: 500,
          seats_available: 0,
        }}
        onBook={() => {}}
      />,
    );

    expect(screen.getByRole("button", { name: "Sold Out" })).toBeDisabled();
  });
});
