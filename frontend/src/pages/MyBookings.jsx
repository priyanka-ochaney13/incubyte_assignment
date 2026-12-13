import { useEffect, useState } from "react";

import { cancelBooking, myBookings } from "../api/bookings";
import { getApiErrorMessage } from "../utils/apiError";


export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cancellingId, setCancellingId] = useState(null);

  async function loadBookings() {
    setLoading(true);
    setError("");

    try {
      setBookings(await myBookings());
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to load bookings."),
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    async function loadInitialBookings() {
      try {
        const results = await myBookings();
        if (active) setBookings(results);
      } catch (err) {
        if (active) {
          setError(
            getApiErrorMessage(err, "Unable to load bookings."),
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadInitialBookings();

    return () => {
      active = false;
    };
  }, []);

  async function handleCancel(bookingId) {
    setCancellingId(bookingId);
    setError("");

    try {
      await cancelBooking(bookingId);
      await loadBookings();
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to cancel this booking."),
      );
    } finally {
      setCancellingId(null);
    }
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
        <h1 className="mb-6 text-3xl font-bold text-gray-900">My Bookings</h1>

        {loading && <p className="text-gray-600">Loading bookings...</p>}

        {error && (
          <p role="alert" className="mb-6 rounded bg-red-50 px-4 py-3 text-red-700">
            {error}
          </p>
        )}

        {!loading && !error && bookings.length === 0 && (
          <p className="text-gray-600">You have no bookings.</p>
        )}

        <div className="grid gap-4">
          {bookings.map((booking) => {
            const eventDate = new Date(booking.event_date);

            return (
              <article
                key={booking.id}
                className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm"
              >
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900">
                      {booking.event_name}
                    </h2>
                    <dl className="mt-3 space-y-1 text-sm text-gray-600">
                      <div>
                        <dt className="inline font-medium text-gray-800">Date: </dt>
                        <dd className="inline">
                          {Number.isNaN(eventDate.getTime())
                            ? booking.event_date
                            : eventDate.toLocaleString()}
                        </dd>
                      </div>
                      <div>
                        <dt className="inline font-medium text-gray-800">Tickets: </dt>
                        <dd className="inline">{booking.tickets}</dd>
                      </div>
                      <div>
                        <dt className="inline font-medium text-gray-800">Total: </dt>
                        <dd className="inline">
                          {booking.total_price === 0 ? "Free" : booking.total_price}
                        </dd>
                      </div>
                      <div>
                        <dt className="inline font-medium text-gray-800">Status: </dt>
                        <dd
                          className={
                            booking.status === "cancelled"
                              ? "inline text-red-700"
                              : "inline text-green-700"
                          }
                        >
                          {booking.status}
                        </dd>
                      </div>
                    </dl>
                  </div>

                  {booking.can_cancel && (
                    <button
                      type="button"
                      onClick={() => handleCancel(booking.id)}
                      disabled={cancellingId === booking.id}
                      className="rounded border border-red-300 px-4 py-2 font-medium text-red-700 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {cancellingId === booking.id ? "Cancelling..." : "Cancel"}
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </main>
  );
}
