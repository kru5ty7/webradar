import { getRotation, withRotation } from "../utilities/rotation";

// Used by both settings panels. The angle belongs to the map being shown.
const RotationControl = ({ mapName, settings, onChange }) => {
  const angle = getRotation(settings, mapName);
  const turn = (by) => onChange(withRotation(settings, mapName, angle + by));
  const button = {
    width: 30, height: 22, borderRadius: 4, cursor: mapName ? "pointer" : "default",
    border: "1px solid rgba(255,255,255,0.2)", background: "rgba(255,255,255,0.06)",
    color: "#b1d0e7", fontSize: 14, lineHeight: 1, opacity: mapName ? 1 : 0.35,
  };

  return (
    <div id="map-rotation" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "4px 0" }}>
      <span style={{ color: "#8ab", fontSize: 12 }} title="Remembered for each map">Rotate Map</span>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <button type="button" style={button} disabled={!mapName} onClick={() => turn(-90)} title="Turn left">⟲</button>
        <span style={{ color: "#b1d0e7", fontSize: 12, fontFamily: "monospace", minWidth: 34, textAlign: "center" }}>{angle}°</span>
        <button type="button" style={button} disabled={!mapName} onClick={() => turn(90)} title="Turn right">⟳</button>
      </div>
    </div>
  );
};

export default RotationControl;
