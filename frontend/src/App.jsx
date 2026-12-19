import { useEffect, useState } from "react";
import Home from "./pages/Home";
import Builder from "./pages/Builder";
import Auth from "./pages/Auth";
import Settings from "./pages/Settings";
import Billing from "./pages/Billing";

function parseRoute() {
  const hash = window.location.hash || "#/";
  const match = hash.match(/^#\/projects\/([\w-]+)/);
  if (match) return { name: "builder", projectId: match[1] };
  if (hash === "#/login") return { name: "login" };
  if (hash === "#/signup") return { name: "signup" };
  if (hash === "#/settings") return { name: "settings" };
  if (hash === "#/billing") return { name: "billing" };
  return { name: "home" };
}

export function goHome() {
  window.location.hash = "#/";
}

export function goProject(projectId) {
  window.location.hash = `#/projects/${projectId}`;
}

function App() {
  const [route, setRoute] = useState(parseRoute);

  useEffect(() => {
    const onChange = () => setRoute(parseRoute());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  if (route.name === "builder") {
    return <Builder key={route.projectId} projectId={route.projectId} />;
  }
  if (route.name === "login") return <Auth mode="login" />;
  if (route.name === "signup") return <Auth mode="signup" />;
  if (route.name === "settings") return <Settings tab="account" onBack={() => { window.location.hash = "#/"; }} />;
  if (route.name === "billing") return <Billing onBack={() => { window.location.hash = "#/"; }} />;
  return <Home />;
}

export default App;
