import { useTheme } from "../context/ThemeContext";

export default function ThemeToggle() {
  const { dark, setPref } = useTheme();
  return (
    <button
      type="button"
      className="btn-secondary !px-3"
      onClick={() => setPref(dark ? "light" : "dark")}
      aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
    >
      <span aria-hidden="true">{dark ? "☀" : "☾"}</span>
      <span className="hidden sm:inline">{dark ? "Light" : "Dark"}</span>
    </button>
  );
}
