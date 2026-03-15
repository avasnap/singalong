import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SongLibrary } from "./pages/SongLibrary";
import { PracticeSession } from "./pages/PracticeSession";
import { ProgressDashboard } from "./pages/ProgressDashboard";
import "./App.css";

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<SongLibrary />} />
          <Route path="/practice/:songId" element={<PracticeSession />} />
          <Route path="/progress/:songId?" element={<ProgressDashboard />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
