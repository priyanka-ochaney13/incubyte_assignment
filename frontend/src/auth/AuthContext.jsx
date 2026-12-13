import { createContext, useContext, useState } from "react";
import client from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(localStorage.getItem("token"));
  const [role, setRole] = useState(localStorage.getItem("role"));

  async function login(email, password) {
    const res = await client.post("/api/auth/login", { email, password });
    localStorage.setItem("token", res.data.access_token);
    setToken(res.data.access_token);

    const me = await client.get("/api/auth/me", {
        headers: { Authorization: `Bearer ${res.data.access_token}` },
    });
    localStorage.setItem("role", me.data.role);
    setRole(me.data.role);
}

  async function register(name, email, password) {
    await client.post("/api/auth/register", { name, email, password });
  }

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    setToken(null);
    setRole(null);
  }

  return (
    <AuthContext.Provider value={{ token, role, login, register, logout, setRole }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);