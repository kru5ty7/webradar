import { getRadarPosition } from "../utilities/utilities";

const STATE_TEXT = {
  planning: "planning route…",
  walking: "walking",
  arrived: "arrived",
  no_path: "no way there",
  no_player: "waiting for you to spawn",
  off_map: "you are off the map",
};

// What the bot means to do: its route and target drawn over the radar.
const BotLayer = ({ plan, mapData, radarImage }) => {
  if (!plan || !mapData || !radarImage || plan.map !== mapData.name) return null;
  const { width: w, height: h } = radarImage.getBoundingClientRect?.() ?? { width: 0, height: 0 };
  if (!w || !h) return null;

  const at = (p) => {
    const r = getRadarPosition(mapData, p);
    return { x: r.x * w, y: r.y * h };
  };
  const route = (plan.path || []).map(at);
  const target = plan.target ? at(plan.target) : null;

  return (
    <svg
      width={w} height={h}
      style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none", zIndex: 15, overflow: "visible" }}
    >
      {route.length > 1 && (
        <polyline
          points={route.map((p) => `${p.x},${p.y}`).join(" ")}
          fill="none" stroke="#38bdf8" strokeWidth={Math.max(2, w * 0.004)}
          strokeDasharray={`${w * 0.012} ${w * 0.008}`} strokeLinejoin="round" strokeLinecap="round"
          style={{ filter: "drop-shadow(0 0 2px #000)" }}
        />
      )}
      {target && (
        <g transform={`translate(${target.x} ${target.y})`} style={{ filter: "drop-shadow(0 0 2px #000)" }}>
          <circle r={w * 0.012} fill="none" stroke="#38bdf8" strokeWidth={Math.max(2, w * 0.004)} />
          <circle r={w * 0.004} fill="#38bdf8" />
        </g>
      )}
    </svg>
  );
};

// What the bot is doing, in the radar's corner. Outside the map's zoom and turn.
export const BotStatus = ({ plan, mapData }) => {
  const text = plan && plan.map === mapData?.name ? STATE_TEXT[plan.state] : null;
  if (!text) return null;
  return (
    <div style={{
      position: "absolute", left: 6, top: 6, zIndex: 20, pointerEvents: "none",
      fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.04em", color: "#bae6fd",
      background: "rgba(0,0,0,0.6)", border: "1px solid rgba(56,189,248,0.5)", borderRadius: 3, padding: "2px 5px",
    }}>
      BOT · {text}
    </div>
  );
};

export default BotLayer;
