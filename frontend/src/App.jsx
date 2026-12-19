import { useEffect, useState } from "react";
import Home from "./pages/Home";
import Builder from "./pages/Builder";

function parseRoute() {
  const hash = window.location.hash || "#/";
  const match = hash.match(/^#\/projects\/([\w-]+)/);
  if (match) return { name: "builder", projectId: match[1] };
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
  return <Home />;
}

export default App;
