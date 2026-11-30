import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { Loading } from "@/components/common/Page";

export const ProtectedRoute = ({ children, role }) => {
  const { user } = useAuth();
  const location = useLocation();
  if (user === null) return <div className="wb-container"><Loading label="Checking your session…" /></div>;
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  if (role && user.role !== role) return <Navigate to="/account" replace />;
  return children;
};
