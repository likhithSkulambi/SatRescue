import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { SimulationProvider } from "./context/SimulationContext";
import { AboutProjectPage } from "./pages/AboutProjectPage";
import { DisasterSimulationPage } from "./pages/DisasterSimulationPage";
import { EmergencyCommsPage } from "./pages/EmergencyCommsPage";
import { LinkBudgetSimulatorPage } from "./pages/LinkBudgetSimulatorPage";
import { NetworkCoverageMapPage } from "./pages/NetworkCoverageMapPage";
import { OverviewDashboard } from "./pages/OverviewDashboard";
import { ReportsExportPage } from "./pages/ReportsExportPage";
import { RescueOperationsPage } from "./pages/RescueOperationsPage";
import { SatelliteConfigPage } from "./pages/SatelliteConfigPage";
import { SimulationAnalyticsPage } from "./pages/SimulationAnalyticsPage";
import { SubscriberDatabasePage } from "./pages/SubscriberDatabasePage";
import { WhatIfExperimentsPage } from "./pages/WhatIfExperimentsPage";

export function AppRoutes() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewDashboard />} />
        <Route path="/satellite" element={<SatelliteConfigPage />} />
        <Route path="/link-budget" element={<LinkBudgetSimulatorPage />} />
        <Route path="/experiments" element={<WhatIfExperimentsPage />} />
        <Route path="/coverage-map" element={<NetworkCoverageMapPage />} />
        <Route path="/subscribers" element={<SubscriberDatabasePage />} />
        <Route path="/disaster" element={<DisasterSimulationPage />} />
        <Route path="/emergency-sos" element={<EmergencyCommsPage />} />
        <Route path="/rescue" element={<RescueOperationsPage />} />
        <Route path="/analytics" element={<SimulationAnalyticsPage />} />
        <Route path="/reports" element={<ReportsExportPage />} />
        <Route path="/about" element={<AboutProjectPage />} />
      </Routes>
    </Layout>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <SimulationProvider>
        <AppRoutes />
      </SimulationProvider>
    </BrowserRouter>
  );
}
