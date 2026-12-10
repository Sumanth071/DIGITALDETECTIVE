import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { ToastProvider } from "@/context/ToastContext";
import { AnalysisProgressPage } from "@/pages/AnalysisProgressPage";
import { AudioInvestigationPage } from "@/pages/AudioInvestigationPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DetailedReportPage } from "@/pages/DetailedReportPage";
import { ImageInvestigationPage } from "@/pages/ImageInvestigationPage";
import { InvestigationHistoryPage } from "@/pages/InvestigationHistoryPage";
import { InvestigationResultsPage } from "@/pages/InvestigationResultsPage";
import { LandingPage } from "@/pages/LandingPage";
import { LoginPage } from "@/pages/LoginPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { RegisterPage } from "@/pages/RegisterPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { TextInvestigationPage } from "@/pages/TextInvestigationPage";
import { VideoInvestigationPage } from "@/pages/VideoInvestigationPage";

export function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigate/image"
              element={
                <ProtectedRoute>
                  <ImageInvestigationPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigate/video"
              element={
                <ProtectedRoute>
                  <VideoInvestigationPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigate/audio"
              element={
                <ProtectedRoute>
                  <AudioInvestigationPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigate/text"
              element={
                <ProtectedRoute>
                  <TextInvestigationPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigations/:id/progress"
              element={
                <ProtectedRoute>
                  <AnalysisProgressPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/investigations/:id/results"
              element={
                <ProtectedRoute>
                  <InvestigationResultsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/history"
              element={
                <ProtectedRoute>
                  <InvestigationHistoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/:id"
              element={
                <ProtectedRoute>
                  <DetailedReportPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <SettingsPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

export default App;
