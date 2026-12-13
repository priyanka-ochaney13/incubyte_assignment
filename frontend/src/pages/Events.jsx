import { useEffect, useState } from "react";

import { listEvents } from "../api/events";
import BookDialog from "../components/BookDialog";
import EventCard from "../components/EventCard";


export default function Events() {
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadEvents() {
    setLoading(true);
    setError("");

    try {
      setEvents(await listEvents());
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load events.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadEvents();
  }, []);

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <h1 className="mb-6 text-3xl font-bold text-gray-900">Events</h1>

        {loading && <p className="text-gray-600">Loading events...</p>}

        {error && (
          <p role="alert" className="mb-6 rounded bg-red-50 px-4 py-3 text-red-700">
            {error}
          </p>
        )}

        {!loading && !error && events.length === 0 && (
          <p className="text-gray-600">No events are available.</p>
        )}

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              onBook={setSelectedEvent}
            />
          ))}
        </div>
      </div>

      <BookDialog
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onBooked={loadEvents}
      />
    </main>
  );
}
