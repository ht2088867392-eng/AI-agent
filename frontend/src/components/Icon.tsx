const paths: Record<string, string> = {
  book: "M3 4h6a4 4 0 0 1 3 1 4 4 0 0 1 3-1h6v16h-6a4 4 0 0 0-3 1 4 4 0 0 0-3-1H3V4Zm9 1v16",
  spark: "m12 2 2.6 6.7L21 12l-6.4 2.9L12 22l-2.7-7.1L3 12l6.3-3.3L12 2Z",
  chat: "M21 11a8 8 0 0 1-8 8H5l-3 3V11a9 9 0 0 1 19 0Z",
  memory: "M5 8V5h14v14H5V8Zm3-6v3m8-3v3M2 8h3m-3 8h3m14-8h3m-3 8h3M8 19v3m8-3v3M9 9h6v6H9Z",
  plus: "M12 5v14M5 12h14", trash: "M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7",
  menu: "M4 6h16M4 12h16M4 18h16", close: "m6 6 12 12M6 18 18 6", arrow: "M12 19V5m-6 6 6-6 6 6",
};
export default function Icon({ name }: { name: string }) {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d={paths[name] || paths.spark} /></svg>;
}
