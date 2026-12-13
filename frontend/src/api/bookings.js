import client from "./client";


export async function bookEvent(eventId, tickets) {
  const response = await client.post("/api/bookings", {
    event_id: eventId,
    tickets,
  });
  return response.data;
}


export async function myBookings() {
  const response = await client.get("/api/bookings/me");
  return response.data;
}


export async function cancelBooking(id) {
  const response = await client.delete(`/api/bookings/${id}`);
  return response.data;
}
