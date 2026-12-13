import { useEffect, useState } from "react";

import { bookEvent } from "../api/bookings";


export default function BookDialog({ event, onClose, onBooked }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setTickets(1);
    setError("");
  }, [event]);

  if (!event) return null;

  async function handleConfirm(eventSubmit) {
    eventSubmit.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await bookEvent(event.id, tickets);
      onBooked?.();
      onClose();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to book this event. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="book-dialog-title"
      onMouseDown={(eventClick) => {
        if (eventClick.target === eventClick.currentTarget) onClose();
      }}
    >
      <form
        onSubmit={handleConfirm}
        className="w-full max-w-sm rounded-lg bg-white p-6 shadow-xl"
      >
        <h2 id="book-dialog-title" className="text-xl font-semibold text-gray-900">
          Book {event.name}
        </h2>

        {error && (
          <p role="alert" className="mt-4 rounded bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </p>
        )}

        <label htmlFor="tickets" className="mt-5 block text-sm font-medium text-gray-700">
          Tickets
        </label>
        <input
          id="tickets"
          type="number"
          min="1"
          max={event.seats_available}
          value={tickets}
          onChange={(eventChange) =>
            setTickets(Number(eventChange.target.value))
          }
          className="mt-1 w-full rounded border border-gray-300 px-3 py-2 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
        />

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-gray-300 px-4 py-2 text-gray-700 hover:bg-gray-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={
              submitting ||
              !Number.isInteger(tickets) ||
              tickets < 1 ||
              tickets > event.seats_available
            }
            className="rounded bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-300"
          >
            Confirm
          </button>
        </div>
      </form>
    </div>
  );
}
