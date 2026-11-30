import "@/App.css";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Layout } from "@/components/layout/Layout";
import { ProtectedRoute } from "@/components/common/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";
import { I18nProvider } from "@/i18n";
import Landing from "@/pages/Landing";
import Dashboard from "@/pages/Dashboard";
import MapPage from "@/pages/MapPage";
import Services from "@/pages/Services";
import ServiceDetail from "@/pages/ServiceDetail";
import Countries from "@/pages/Countries";
import CountryDetail from "@/pages/CountryDetail";
import History from "@/pages/History";
import Compare from "@/pages/Compare";
import Contribute from "@/pages/Contribute";
import Coverage from "@/pages/Coverage";
import Alerts from "@/pages/Alerts";
import ApiDocs from "@/pages/ApiDocs";
import Methodology from "@/pages/Methodology";
import Roadmap from "@/pages/Roadmap";
import DocPage from "@/pages/DocPage";
import Account from "@/pages/Account";
import Admin from "@/pages/Admin";
import NotFound from "@/pages/NotFound";
import { Login, Register } from "@/pages/Auth";

const ThemedToaster = () => {
  const { theme } = useTheme();
  return <Toaster theme={theme} position="bottom-right" />;
};

function App() {
  return (
    <ThemeProvider>
      <I18nProvider>
        <AuthProvider>
          <TooltipProvider delayDuration={150}>
            <BrowserRouter>
              <Routes>
                <Route element={<Layout />}>
                  <Route index element={<Landing />} />
                  <Route path="dashboard" element={<Dashboard />} />
                  <Route path="map" element={<MapPage />} />
                  <Route path="services" element={<Services />} />
                  <Route path="services/:slug" element={<ServiceDetail />} />
                  <Route path="countries" element={<Countries />} />
                  <Route path="countries/:code" element={<CountryDetail />} />
                  <Route path="history" element={<History />} />
                  <Route path="compare" element={<Compare />} />
                  <Route path="contribute" element={<Contribute />} />
                  <Route path="coverage" element={<Coverage />} />
                  <Route path="alerts" element={<Alerts />} />
                  <Route path="developers" element={<ApiDocs />} />
                  <Route path="methodology" element={<Methodology />} />
                  <Route path="roadmap" element={<Roadmap />} />
                  <Route path="docs/:name" element={<DocPage />} />
                  <Route path="login" element={<Login />} />
                  <Route path="register" element={<Register />} />
                  <Route path="account" element={<ProtectedRoute><Account /></ProtectedRoute>} />
                  <Route path="admin" element={<ProtectedRoute role="admin"><Admin /></ProtectedRoute>} />
                  <Route path="*" element={<NotFound />} />
                </Route>
              </Routes>
            </BrowserRouter>
            <ThemedToaster />
          </TooltipProvider>
        </AuthProvider>
      </I18nProvider>
    </ThemeProvider>
  );
}

export default App;
