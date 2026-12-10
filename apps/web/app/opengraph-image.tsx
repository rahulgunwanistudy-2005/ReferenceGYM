import { ImageResponse } from "next/og";
import { PITCH } from "@/lib/copy";

export const alt = "Referee Gym: a sentence from a paper with “caused” struck out in red and “were associated with” written back.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          padding: 56,
          background: "#dbe0db",
          fontFamily: "Georgia, serif",
        }}
      >
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            padding: "56px 64px",
            background: "#fbfaf5",
            color: "#1b2129",
            boxShadow: "0 10px 30px rgba(27,33,41,0.25)",
          }}
        >
          <div style={{ display: "flex", fontSize: 30, color: "#545b61", fontFamily: "sans-serif" }}>Referee Gym</div>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "baseline", fontSize: 54, lineHeight: 1.25 }}>
            <span>Skipping breakfast&nbsp;</span>
            <span style={{ textDecoration: "line-through", textDecorationColor: "#b3211b", color: "#545b61" }}>
              caused
            </span>
            <span style={{ color: "#b3211b", fontStyle: "italic", fontWeight: 700 }}>&nbsp;was associated with&nbsp;</span>
            <span>lower grades.</span>
          </div>
          <div style={{ display: "flex", fontSize: 26, lineHeight: 1.4, color: "#1b2129", fontFamily: "sans-serif" }}>
            {PITCH}
          </div>
        </div>
      </div>
    ),
    size,
  );
}
