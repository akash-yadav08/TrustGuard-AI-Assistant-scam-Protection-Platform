/** Palette taken from the reference screenshot: warm off-white paper, black ink, and
 *  pastel lavender / periwinkle / cyan / mint / pale-blue accents with one orange tag colour.
 *  Theme-dependent colours are CSS variables (see src/index.css) so dark mode is one class. */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        paper: "var(--paper)",
        surface: "var(--surface)",
        ink: "var(--ink)",
        muted: "var(--muted)",
        line: "var(--line)",
        lavender: "#B9A9F3",
        violet: "#9F8FE8",
        periwinkle: "#A9BBF9",
        cyan: "#7FE3F4",
        mint: "#93E6CF",
        sky: "#D8E7FB",
        amber: "#F7A64A",
      },
      fontFamily: {
        display: ['"Space Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      backgroundImage: {
        "grad-card": "linear-gradient(135deg, #B9A9F3 0%, #A9BBF9 50%, #7FE3F4 100%)",
        "grad-soft": "linear-gradient(135deg, #D8E7FB 0%, #B9A9F3 100%)",
      },
    },
  },
  plugins: [],
};
