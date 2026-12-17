import { memo, useEffect, useState } from "react";
import { UPRIGHT } from "../utilities/rotation";

// Callouts are bundled locally in public/data/{map}/callouts.json

// Memoised on its props, which change only with the map, the radar size or the
// toggle: the labels are not rebuilt on every game frame. Size comes in as
// width/height (not read off the image) so a resize still re-renders it.
const CalloutLayer = ({ mapName, width: w, height: h, enabled = true }) => {
  const [callouts, setCallouts] = useState([]);

  useEffect(() => {
    if (!mapName || !enabled) return;
    setCallouts([]);
    fetch(`./data/${mapName}/callouts.json`)
      .then((r) => r.json())
      .then((data) => setCallouts(data.callouts || []))
      .catch(() => setCallouts([])); // map not supported, silently hide
  }, [mapName, enabled]);

  // Hooks above run on every render; returning before them would break React's
  // hook order when the toggle is flipped.
  if (!enabled || callouts.length === 0 || !w || !h) return null;

  return (
    <>
      {callouts.map((c) => (
        <div
          key={c.name}
          style={{
            position: "absolute",
            left: w * c.x,
            top: h * c.y,
            transform: `translate(-50%, -50%) ${UPRIGHT}`,
            pointerEvents: "none",
            zIndex: 20,
          }}
        >
          <span
            style={{
              fontSize: "0.55rem",
              fontWeight: 700,
              color: "#fff",
              background: "rgba(0,0,0,0.55)",
              borderRadius: 3,
              padding: "1px 3px",
              whiteSpace: "nowrap",
              letterSpacing: "0.02em",
              textShadow: "0 1px 2px rgba(0,0,0,0.9)",
              userSelect: "none",
            }}
          >
            {c.name}
          </span>
        </div>
      ))}
    </>
  );
};

export default memo(CalloutLayer);

