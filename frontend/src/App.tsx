import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { Spinner } from "./components/ui";
import AppLayout from "./layouts/AppLayout";
import AnalysisDetail from "./pages/AnalysisDetail";
import ForgotPassword from "./pages/ForgotPassword";
import History from "./pages/History";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import MessageAnalyzer from "./pages/MessageAnalyzer";
import Register from "./pages/Register";
import Reports from "./pages/Reports";
import ResetPassword from "./pages/ResetPassword";
import ScreenshotAnalyzer from "./pages/ScreenshotAnalyzer";
import Settings from "./pages/Settings";
import UrlScanner from "./pages/UrlScanner";

// The dashboard pulls in the charting library, so it is loaded on demand.
const Dashboard = lazy(() => import("./pages/Dashboard"));

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />

      <Route path="/app" element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Suspense fallback={<Spinner label="Loading dashboard" />}><Dashboard /></Suspense>} />
          <Route path="message" element={<MessageAnalyzer />} />
          <Route path="url" element={<UrlScanner />} />
          <Route path="screenshot" element={<ScreenshotAnalyzer />} />
          <Route path="history" element={<History />} />
          <Route path="history/:id" element={<AnalysisDetail />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<Settings />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
