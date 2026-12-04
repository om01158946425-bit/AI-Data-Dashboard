import { ReactNode } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./contexts/AuthContext";
import Header from "./components/Header";
import AppLayout from "./components/AppLayout";
import Landing from "./pages/Landing";
import Home from "./pages/Home";
import AuthPage from "./pages/AuthPage";
import Pricing from "./pages/Pricing";
import PublicDashboard from "./pages/PublicDashboard";
import DashboardHome from "./pages/DashboardHome";
import Projects from "./pages/Projects";
import ProjectPage from "./pages/ProjectPage";
import DatasetPage from "./pages/DatasetPage";
import UploadPage from "./pages/UploadPage";
import ReportsPage from "./pages/ReportsPage";
import SharedPage from "./pages/SharedPage";
import SettingsPage from "./pages/SettingsPage";

const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
const Shell = ({ children }: { children: ReactNode }) => <><Header />{children}</>;

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/pricing" element={<Shell><Pricing /></Shell>} />
            <Route path="/app" element={<Shell><Home /></Shell>} />
            <Route path="/login" element={<Shell><AuthPage mode="login" /></Shell>} />
            <Route path="/register" element={<Shell><AuthPage mode="register" /></Shell>} />
            <Route path="/s/:token" element={<Shell><PublicDashboard /></Shell>} />
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<DashboardHome />} />
              <Route path="/projects" element={<Projects />} />
              <Route path="/projects/:id" element={<ProjectPage />} />
              <Route path="/datasets/:id" element={<DatasetPage />} />
              <Route path="/upload" element={<UploadPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/shared" element={<SharedPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
