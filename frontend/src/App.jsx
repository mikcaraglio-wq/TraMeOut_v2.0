import { Route, Routes } from "react-router-dom";
import EditAthletePage from "./pages/EditAthletePage";
import HomePage from "./pages/HomePage";

// Each Route maps a URL to a page component.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/athletes/:id/edit" element={<EditAthletePage />} />
    </Routes>
  );
}
