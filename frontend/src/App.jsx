import { Route, Routes } from "react-router-dom";
import ActivityPage from "./pages/ActivityPage";
import EditActivityPage from "./pages/EditActivityPage";
import AthletePage from "./pages/AthletePage";
import EditAthletePage from "./pages/EditAthletePage";
import HomePage from "./pages/HomePage";

/**
 * The "map" of the application: which URL shows which page.
 * The part starting with ":" (like ":id") is a variable that the page
 * reads with useParams().
 */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/athletes/:id" element={<AthletePage />} />
      <Route path="/athletes/:id/edit" element={<EditAthletePage />} />
      <Route path="/activities/:id" element={<ActivityPage />} />
      <Route path="/activities/:id/edit" element={<EditActivityPage />} />
    </Routes>
  );
}
