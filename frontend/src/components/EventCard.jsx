export default function EventCard({ event, onBook }) {
  const eventDate = new Date(event.event_date);
  const hasStarted = Number.isNaN(eventDate.getTime()) || eventDate <= new Date();
  const soldOut = event.seats_available === 0;
  const disabled = soldOut || hasStarted;

  return (
    <article className="flex h-full flex-col rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
      <div className="mb-4">
        <p className="mb-1 text-sm font-medium uppercase tracking-wide text-blue-600">
          {event.category}
        </p>
        <h2 className="text-xl font-semibold text-gray-900">{event.name}</h2>
      </div>

      <dl className="mb-5 space-y-2 text-sm text-gray-600">
        <div>
          <dt className="inline font-medium text-gray-800">Venue: </dt>
          <dd className="inline">{event.venue}</dd>
        </div>
        <div>
          <dt className="inline font-medium text-gray-800">Date: </dt>
          <dd className="inline">
            {Number.isNaN(eventDate.getTime())
              ? event.event_date
              : eventDate.toLocaleString()}
          </dd>
        </div>
        <div>
          <dt className="inline font-medium text-gray-800">Price: </dt>
          <dd className="inline">
            {event.ticket_price === 0 ? "Free" : `${event.ticket_price}`}
          </dd>
        </div>
        <div>
          <dt className="inline font-medium text-gray-800">Seats available: </dt>
          <dd className="inline">{event.seats_available}</dd>
        </div>
      </dl>

      <button
        type="button"
        onClick={() => onBook(event)}
        disabled={disabled}
        className="mt-auto w-full rounded bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-300"
      >
        {soldOut ? "Sold Out" : hasStarted ? "Started" : "Book"}
      </button>
    </article>
  );
}
