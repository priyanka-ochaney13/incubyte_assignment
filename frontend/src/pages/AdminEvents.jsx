import { useEffect, useState } from "react";

import {
  addSeats,
  deleteEvent,
  listEvents,
} from "../api/events";
import EventForm from "../components/EventForm";


export default function AdminEvents() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formMode, setFormMode] = useState(null);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [seatAmounts, setSeatAmounts] = useState({});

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
    let active = true;

    async function loadInitialEvents() {
      try {
        const results = await listEvents();
        if (active) setEvents(results);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load events.",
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

  function openCreate() {
    setSelectedEvent(null);
    setFormMode("create");
  }

  function openEdit(event) {
    setSelectedEvent(event);
    setFormMode("edit");
  }

  function closeForm() {
    setFormMode(null);
    setSelectedEvent(null);
  }

  async function handleSaved() {
    closeForm();
    await loadEvents();
  }

  async function handleDelete(event) {
    if (!window.confirm(`Delete "${event.name}"?`)) return;

    setError("");
    try {
      await deleteEvent(event.id);
      await loadEvents();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to delete the event.",
      );
    }
  }

  async function handleAddSeats(event) {
    const seats = Number(seatAmounts[event.id]);
    setError("");

    if (!Number.isInteger(seats) || seats < 1) {
      setError("Seats must be a positive whole number.");
      return;
    }

    try {
      await addSeats(event.id, seats);
      setSeatAmounts((current) => ({
        ...current,
        [event.id]: "",
      }));
      await loadEvents();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to add seats.",
      );
    }
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <div className="mb-6 flex items-center justify-between gap-4">
          <h1 className="text-3xl font-bold text-gray-900">Manage Events</h1>
          <button
            type="button"
            onClick={openCreate}
            className="rounded bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
          >
            Create event
          </button>
        </div>

        {error && (
          <p role="alert" className="mb-6 rounded bg-red-50 px-4 py-3 text-red-700">
            {error}
          </p>
        )}

        {loading ? (
          <p className="text-gray-600">Loading events...</p>
        ) : events.length === 0 ? (
          <p className="text-gray-600">No events are available.</p>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {events.map((event) => (
              <article
                key={event.id}
                className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm"
              >
                <h2 className="text-xl font-semibold text-gray-900">{event.name}</h2>
                <p className="mt-1 text-sm text-gray-600">{event.category}</p>

                <dl className="mt-4 space-y-1 text-sm text-gray-600">
                  <div>
                    <dt className="inline font-medium text-gray-800">Venue: </dt>
                    <dd className="inline">{event.venue}</dd>
                  </div>
                  <div>
                    <dt className="inline font-medium text-gray-800">Date: </dt>
                    <dd className="inline">
                      {new Date(event.event_date).toLocaleString()}
                    </dd>
                  </div>
                  <div>
                    <dt className="inline font-medium text-gray-800">Seats: </dt>
                    <dd className="inline">{event.seats_available}</dd>
                  </div>
                </dl>

                <div className="mt-5 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => openEdit(event)}
                    className="rounded border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(event)}
                    className="rounded border border-red-300 px-3 py-2 text-sm text-red-700 hover:bg-red-50"
                  >
                    Delete
                  </button>
                </div>

                <div className="mt-4 flex gap-2">
                  <input
                    type="number"
                    min="1"
                    value={seatAmounts[event.id] ?? ""}
                    onChange={(eventChange) =>
                      setSeatAmounts((current) => ({
                        ...current,
                        [event.id]: eventChange.target.value,
                      }))
                    }
                    aria-label={`Seats to add to ${event.name}`}
                    className="w-24 rounded border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
                  />
                  <button
                    type="button"
                    onClick={() => handleAddSeats(event)}
                    className="rounded bg-green-600 px-3 py-2 text-sm font-medium text-white hover:bg-green-700"
                  >
                    Add Seats
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      {formMode && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-lg bg-white p-6 shadow-xl">
            <h2 className="mb-5 text-xl font-semibold text-gray-900">
              {formMode === "edit" ? "Edit event" : "Create event"}
            </h2>
            <EventForm
              mode={formMode}
              event={selectedEvent}
              onSaved={handleSaved}
              onCancel={closeForm}
            />
          </div>
        </div>
      )}
    </main>
  );
}
