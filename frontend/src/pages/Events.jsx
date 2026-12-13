import { useEffect, useState } from "react";

import { listEvents } from "../api/events";
import BookDialog from "../components/BookDialog";
import EventCard from "../components/EventCard";
import SearchFilters from "../components/SearchFilters";
import { getApiErrorMessage } from "../utils/apiError";


export default function Events() {
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filtersApplied, setFiltersApplied] = useState(false);

  async function loadEvents() {
    setLoading(true);
    setError("");

    try {
      setEvents(await listEvents());
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to load events."),
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    async function loadInitialEvents() {
      try {
        const results = await listEvents();
        if (active) setEvents(results);
      } catch (err) {
        if (active) {
          setError(
            getApiErrorMessage(err, "Unable to load events."),
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadInitialEvents();

    return () => {
      active = false;
    };
  }, []);

  function showFilteredResults(results) {
    setFiltersApplied(true);
    setError("");
    setEvents(results);
  }

  function clearFilters() {
    setFiltersApplied(false);
    loadEvents();
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <h1 className="mb-6 text-3xl font-bold text-gray-900">Events</h1>

        <SearchFilters
          onResults={showFilteredResults}
          onClear={clearFilters}
        />

        {loading && <p className="text-gray-600">Loading events...</p>}

        {error && (
          <p role="alert" className="mb-6 rounded bg-red-50 px-4 py-3 text-red-700">
            {error}
          </p>
        )}

        {!loading && !error && events.length === 0 && (
          <p className="text-gray-600">
            {filtersApplied ? "No events match your filters." : "No events are available."}
          </p>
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
        key={selectedEvent?.id ?? "closed"}
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onBooked={loadEvents}
      />
    </main>
  );
}
