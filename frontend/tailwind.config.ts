import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        paper: "#f5f2ea",
        card: "#fdfbf6",
        wash: "#efe9dc",
        ink: "#1d1a16",
        soft: "#57514a",
        muted: "#8a8377",
        line: "#e2dccd",
        accent: { DEFAULT: "#b23a2c", deep: "#8f2d22" },
        danger: "#b23a2c",
      },
      fontFamily: {
        display: ['"Noto Serif KR"', '"Nanum Myeongjo"', "serif"],
        body: [
          '"Pretendard Variable"',
          "Pretendard",
          '"Apple SD Gothic Neo"',
          '"Malgun Gothic"',
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
