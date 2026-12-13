import { useState } from "react";

import { searchEvents } from "../api/events";
import { getApiErrorMessage } from "../utils/apiError";


const emptyFilters = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  price_min: "",
  price_max: "",
};


export default function SearchFilters({ onResults, onClear }) {
  const [filters, setFilters] = useState(emptyFilters);
  const [error, setError] = useState("");

  function updateFilter(event) {
    const { name, value } = event.target;
    setFilters((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const params = Object.fromEntries(
      Object.entries(filters).filter(([, value]) => value !== ""),
    );

    if (Object.keys(params).length === 0) {
      onClear();
      return;
    }

    try {
      onResults(await searchEvents(params));
    } catch (err) {
      setError(
        getApiErrorMessage(
          err,
          "Unable to search events.",
        ),
      );
    }
  }

  function handleClear() {
    setFilters(emptyFilters);
    setError("");
    onClear();
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mb-6 rounded-lg border border-gray-200 bg-white p-4 shadow-sm"
    >
      {error && (
        <p role="alert" className="mb-4 rounded bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          ["name", "Name"],
          ["venue", "Venue"],
          ["category", "Category"],
        ].map(([name, label]) => (
          <label key={name} className="text-sm font-medium text-gray-700">
            {label}
            <input
              name={name}
              value={filters[name]}
              onChange={updateFilter}
              className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </label>
        ))}

        <label className="text-sm font-medium text-gray-700">
          Date from
          <input
            name="date_from"
            type="datetime-local"
            value={filters.date_from}
            onChange={updateFilter}
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="text-sm font-medium text-gray-700">
          Date to
          <input
            name="date_to"
            type="datetime-local"
            value={filters.date_to}
            onChange={updateFilter}
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="text-sm font-medium text-gray-700">
          Min price
          <input
            name="price_min"
            type="number"
            min="0"
            value={filters.price_min}
            onChange={updateFilter}
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="text-sm font-medium text-gray-700">
          Max price
          <input
            name="price_max"
            type="number"
            min="0"
            value={filters.price_max}
            onChange={updateFilter}
            className="mt-1 w-full rounded border border-gray-300 px-3 py-2 font-normal outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </label>
      </div>

      <div className="mt-4 flex gap-3">
        <button
          type="submit"
          className="rounded bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
        >
          Search
        </button>
        <button
          type="button"
          onClick={handleClear}
          className="rounded border border-gray-300 px-4 py-2 text-gray-700 hover:bg-gray-50"
        >
          Clear
        </button>
      </div>
    </form>
  );
}
