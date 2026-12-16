/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      // The neo-brutalist palette from src/styles/variables.css, namespaced so Tailwind's own
      // colour scales (yellow-100, red-500, …) keep working.
      colors: {
        neo: {
          ink: "#171717",
          paper: "#f4efe4",
          surface: "#fffdf8",
          blue: "#8cbcff",
          purple: "#b99cff",
          green: "#a9e76c",
          pink: "#ff9fca",
          yellow: "#ffd84d",
        },
      },
      fontFamily: {
        mono: ['"DM Mono"', '"JetBrains Mono"', '"Fira Code"', "monospace"],
      },
      borderWidth: {
        3: "3px",
      },
      boxShadow: {
        neo: "4px 4px 0 #171717",
        "neo-md": "7px 7px 0 #171717",
        "neo-lg": "10px 10px 0 #171717",
      },
    },
  },
  plugins: [],
}
