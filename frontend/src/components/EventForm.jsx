import { useState } from "react";

import { createEvent, updateEvent } from "../api/events";
import { getApiErrorMessage } from "../utils/apiError";


const emptyEvent = {
  event_code: "",
  name: "",
  venue: "",
  category: "",
  event_date: "",
  ticket_price: 0,
  seats_available: 0,
};


function toDatetimeLocal(value) {
  if (!value) return "";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";

  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}


export default function EventForm({ mode = "create", event = null, onSaved, onCancel }) {
  const [form, setForm] = useState(() => {
    if (mode === "edit" && event) {
      return {
        event_code: event.event_code ?? "",
        name: event.name ?? "",
        venue: event.venue ?? "",
        category: event.category ?? "",
        event_date: toDatetimeLocal(event.event_date),
        ticket_price: event.ticket_price ?? 0,
        seats_available: event.seats_available ?? 0,
      };
    }
    return emptyEvent;
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function handleSubmit(eventSubmit) {
    eventSubmit.preventDefault();
    setError("");
    setSubmitting(true);

    const payload = {
      ...form,
      ticket_price: Number(form.ticket_price),
      seats_available: Number(form.seats_available),
      event_date: new Date(form.event_date).toISOString(),
    };

    try {
      if (mode === "edit") {
        await updateEvent(event.id, payload);
      } else {
        await createEvent(payload);
      }
      onSaved?.();
    } catch (err) {
      setError(
        getApiErrorMessage(
          err,
          "Unable to save the event.",
        ),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && (
        <p role="alert" className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {[
          ["event_code", "Event code", "text"],
          ["name", "Name", "text"],
          ["venue", "Venue", "text"],
          ["category", "Category", "text"],
        ].map(([field, label, type]) => (
          <label key={field} className="text-sm font-medium text-gray-700">
            {label}
            <input
              type={type}
              value={form[field]}
              onChange={(eventChange) =>
                updateField(field, eventChange.target.value)
              }
              required
              className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </label>
        ))}

        <label className="text-sm font-medium text-gray-700">
          Event date
          <input
            type="datetime-local"
            value={form.event_date}
            onChange={(eventChange) =>
              updateField("event_date", eventChange.target.value)
            }
            required
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="text-sm font-medium text-gray-700">
          Ticket price
          <input
            type="number"
            min="0"
            value={form.ticket_price}
            onChange={(eventChange) =>
              updateField("ticket_price", eventChange.target.value)
            }
            required
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>

        {mode === "create" && (
          <label className="text-sm font-medium text-gray-700">
            Seats available
            <input
              type="number"
              min="0"
              value={form.seats_available}
              onChange={(eventChange) =>
                updateField("seats_available", eventChange.target.value)
              }
              required
              className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </label>
        )}
      </div>

      <div className="flex justify-end gap-3">
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="rounded border border-gray-300 px-4 py-2 text-gray-700 hover:bg-gray-50"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={submitting}
          className="rounded bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-300"
        >
          {submitting
            ? "Saving..."
            : mode === "edit"
              ? "Save changes"
              : "Create event"}
        </button>
      </div>
    </form>
  );
}
