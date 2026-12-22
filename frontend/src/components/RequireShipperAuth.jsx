import { Navigate, Outlet, useLocation } from "react-router-dom";

export default function RequireShipperAuth() {
  const location = useLocation();
  const token = localStorage.getItem("shipper_access_token");
  return token ? <Outlet /> : <Navigate to="/expediteur/login" replace state={{ from: location }} />;
}
