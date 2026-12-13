import client from "./client";


export async function listEvents() {
  const response = await client.get("/api/events");
  return response.data;
}


export async function searchEvents(filters = {}) {
  const response = await client.get("/api/events/search", { params: filters });
  return response.data;
}


export async function createEvent(data) {
  const response = await client.post("/api/events", data);
  return response.data;
}


export async function updateEvent(id, data) {
  const response = await client.put(`/api/events/${id}`, data);
  return response.data;
}


export async function deleteEvent(id) {
  await client.delete(`/api/events/${id}`);
}


export async function addSeats(id, seats) {
  const response = await client.post(`/api/events/${id}/add-seats`, { seats });
  return response.data;
}
