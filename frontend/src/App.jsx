import { BrowserRouter, Outlet, Route, Routes } from "react-router-dom";

import AdminRoute from "./auth/AdminRoute";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import ProtectedRoute from "./auth/ProtectedRoute";
import Navbar from "./components/Navbar";
import AdminEvents from "./pages/AdminEvents";
import Events from "./pages/Events";
import Login from "./pages/Login";
import MyBookings from "./pages/MyBookings";
import Register from "./pages/Register";


function AuthenticatedLayout() {
  const { token } = useAuth();

  if (!token) {
    return <Outlet />;
  }

  return (
    <>
      <Navbar />
      <Outlet />
    </>
  );
}


export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<AuthenticatedLayout />}>
              <Route path="/" element={<Events />} />
              <Route path="/bookings" element={<MyBookings />} />

              <Route element={<AdminRoute />}>
                <Route path="/admin" element={<AdminEvents />} />
              </Route>
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
