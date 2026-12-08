import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { AUTH_EVENT, getToken, logout } from "./api/client";
import ActivityPage from "./pages/ActivityPage";
import EditActivityPage from "./pages/EditActivityPage";
import AthletePage from "./pages/AthletePage";
import EditAthletePage from "./pages/EditAthletePage";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";

/**
 * The "map" of the application: which URL shows which page.
 * The part starting with ":" (like ":id") is a variable that the page
 * reads with useParams().
 *
 * Until there is a login token, only the login page is shown. The token
 * disappears when we log out or when the server rejects it (see client.js),
 * and then the login page comes back by itself.
 */
export default function App() {
  const [loggedIn, setLoggedIn] = useState(() => Boolean(getToken()));

  useEffect(() => {
    const refresh = () => setLoggedIn(Boolean(getToken()));
    window.addEventListener(AUTH_EVENT, refresh);
    return () => window.removeEventListener(AUTH_EVENT, refresh);
  }, []);

  if (!loggedIn) return <LoginPage onLogin={() => setLoggedIn(true)} />;

  return (
    <>
      <button
        onClick={logout}
        style={{ position: "fixed", top: 8, right: 12, zIndex: 1000 }}
      >
        Log out
      </button>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/athletes/:id" element={<AthletePage />} />
        <Route path="/athletes/:id/edit" element={<EditAthletePage />} />
        <Route path="/activities/:id" element={<ActivityPage />} />
        <Route path="/activities/:id/edit" element={<EditActivityPage />} />
      </Routes>
    </>
  );
}
