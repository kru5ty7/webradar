import ColorField from "./ColorField";
import { useState } from "react";
import RotationControl from "./RotationControl";

const Toggle = ({ checked, onToggle, label }) => (
  <div
    onClick={onToggle}
    className="flex items-center justify-between p-3 rounded-lg hover:bg-radar-secondary/20 transition-colors cursor-pointer select-none"
  >
    <span className="text-radar-secondary text-sm">{label}</span>
    <div style={{
      width: 36, height: 20, borderRadius: 10, flexShrink: 0,
      background: checked ? "#4ade80" : "rgba(255,255,255,0.18)",
      position: "relative", transition: "background 0.15s",
    }}>
      <div style={{
        position: "absolute", width: 14, height: 14, borderRadius: "50%",
        background: "#fff", top: 3, transition: "left 0.15s",
        left: checked ? 19 : 3,
      }} />
    </div>
  </div>
);

const SettingsButton = ({ settings, onSettingsChange, mapName }) => {
  const [isOpen, setIsOpen] = useState(false);
  const toggle = (key) => onSettingsChange({ ...settings, [key]: !settings[key] });

  return (
    <div className="z-50">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-1 transition-all rounded-xl"
      >
        <img className="w-[1.3rem]" src="./assets/icons/cog.svg" />
        <span className="text-radar-primary">Settings</span>
      </button>

      {isOpen && (
        <div
          className="absolute right-0 mt-2 w-64 bg-radar-panel/90 backdrop-blur-lg rounded-xl p-4 shadow-xl border border-radar-secondary/20 max-h-[80vh] overflow-y-auto"
          style={{ zIndex: 9999 }}
        >
          <h3 className="text-radar-primary text-lg font-semibold mb-4">Radar Settings</h3>

          <div className="space-y-3">
            <RotationControl mapName={mapName} settings={settings} onChange={onSettingsChange} />

            {/* Dot size */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-radar-secondary text-sm">Dot Size</span>
                <span id="lbl-dotSize" className="text-radar-primary text-sm font-mono">{settings.dotSize}x</span>
              </div>
              <input
                type="range" min="0.5" max="2" step="0.1"
                defaultValue={settings.dotSize}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-dotSize").textContent = v.toFixed(1) + "x";
                  onSettingsChange({ ...settings, dotSize: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
            </div>

            {/* Level marker size */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-radar-secondary text-sm">Height Marker Size</span>
                <span id="lbl-heightMarkerScale" className="text-radar-primary text-sm font-mono">{(settings.heightMarkerScale ?? 1).toFixed(1)}x</span>
              </div>
              <input
                type="range" min="0.5" max="3" step="0.1"
                defaultValue={settings.heightMarkerScale ?? 1}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-heightMarkerScale").textContent = v.toFixed(1) + "x";
                  onSettingsChange({ ...settings, heightMarkerScale: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
            </div>

            {/* Height marker threshold */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-radar-secondary text-sm">Height Threshold</span>
                <span id="lbl-heightMarkerThreshold" className="text-radar-primary text-sm font-mono">{Math.round(settings.heightMarkerThreshold ?? 48)} u</span>
              </div>
              <input
                type="range" min="16" max="200" step="4"
                defaultValue={settings.heightMarkerThreshold ?? 48}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-heightMarkerThreshold").textContent = Math.round(v) + " u";
                  onSettingsChange({ ...settings, heightMarkerThreshold: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
            </div>

            {/* Bomb size */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-radar-secondary text-sm">Bomb Size</span>
                <span id="lbl-bombSize" className="text-radar-primary text-sm font-mono">{settings.bombSize}x</span>
              </div>
              <input
                type="range" min="0.1" max="2" step="0.1"
                defaultValue={settings.bombSize}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-bombSize").textContent = v.toFixed(1) + "x";
                  onSettingsChange({ ...settings, bombSize: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
            </div>

            {/* Dropped weapons opacity */}
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-radar-secondary text-sm">Dropped Opacity</span>
                <span id="lbl-droppedOpacity" className="text-radar-primary text-sm font-mono">
                  {Math.round((settings.droppedOpacity ?? 1) * 100)}%
                </span>
              </div>
              <input
                type="range" min="0.1" max="1" step="0.05"
                defaultValue={settings.droppedOpacity ?? 1}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-droppedOpacity").textContent = Math.round(v * 100) + "%";
                  onSettingsChange({ ...settings, droppedOpacity: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
            </div>

            {/* Toggles */}
            <div className="space-y-1">
              <div className="ml-4 pl-2 border-l border-radar-secondary/20">
                <div className="text-radar-secondary/50 text-[10px] tracking-widest px-3 pt-1">PLAYERS</div>
                <Toggle label="Show Allies"    checked={!!(settings.showAllies ?? true)}        onToggle={() => toggle("showAllies")} />
                <Toggle label="Ally Names"     checked={!!(settings.showAllyNames ?? false)}    onToggle={() => toggle("showAllyNames")} />
                <Toggle label="Enemy Names"    checked={!!settings.showEnemyNames}              onToggle={() => toggle("showEnemyNames")} />
                <Toggle label="Enemy Height Marker" checked={!!(settings.showEnemyHeightMarker ?? true)} onToggle={() => toggle("showEnemyHeightMarker")} />
                <Toggle label="Ally Height Marker"  checked={!!(settings.showAllyHeightMarker ?? true)}  onToggle={() => toggle("showAllyHeightMarker")} />
              </div>
              <Toggle label="View Cones"       checked={!!settings.showViewCones}               onToggle={() => toggle("showViewCones")} />
              <Toggle label="💨 Smoke"         checked={!!settings.showSmoke}                  onToggle={() => toggle("showSmoke")} />
              <Toggle label="🔥 Molly"         checked={!!settings.showMolly}                  onToggle={() => toggle("showMolly")} />
              <Toggle label="⚡ Flash"         checked={!!settings.showFlash}                  onToggle={() => toggle("showFlash")} />
              <div className="ml-4 pl-2 border-l border-radar-secondary/20">
                <div className="text-radar-secondary/50 text-[10px] tracking-widest px-3 pt-1">UTILITY DISPLAY</div>
                <Toggle label="Circle"         checked={!!(settings.showUtilCircle ?? true)}   onToggle={() => toggle("showUtilCircle")} />
                <Toggle label="Name"           checked={!!(settings.showUtilName ?? true)}     onToggle={() => toggle("showUtilName")} />
                <Toggle label="Emoji"          checked={!!(settings.showUtilEmoji ?? false)}   onToggle={() => toggle("showUtilEmoji")} />
              </div>
              <div className="flex justify-between items-center">
                <span className="text-radar-secondary text-sm">Zoom</span>
                <span id="lbl-zoom" className="text-radar-primary text-sm font-mono">{(settings.zoom ?? 1).toFixed(2)}x</span>
              </div>
              <input
                type="range" min="1" max="4" step="0.25"
                defaultValue={settings.zoom ?? 1}
                onInput={e => {
                  const v = parseFloat(e.target.value);
                  document.getElementById("lbl-zoom").textContent = v.toFixed(2) + "x";
                  onSettingsChange({ ...settings, zoom: v });
                }}
                className="w-full h-2 rounded-lg appearance-none cursor-pointer accent-radar-primary"
              />
              <Toggle label="Follow Me"       checked={!!(settings.followMe ?? false)}        onToggle={() => toggle("followMe")} />
              <Toggle label="Map Callouts"     checked={!!(settings.showCallouts ?? true)}      onToggle={() => toggle("showCallouts")} />
              <Toggle label="Death Cross"      checked={!!(settings.showDeathCross ?? true)}    onToggle={() => toggle("showDeathCross")} />
              <Toggle label="Bomb Pulse"       checked={!!(settings.bombHighlight ?? true)}     onToggle={() => toggle("bombHighlight")} />
              <Toggle label="Dropped Weapons"  checked={!!(settings.showDropped ?? true)}       onToggle={() => toggle("showDropped")} />
              <Toggle label="Auto Update"      checked={!!(settings.autoUpdate ?? true)}        onToggle={() => toggle("autoUpdate")} />
            </div>

            {/* Smoke color */}
            <div className="pt-1">
              <span className="text-radar-secondary text-sm block mb-2">Smoke Color</span>
              <div className="flex items-center gap-2 flex-wrap">
                {["#2c3138","#5c636c","#9aa3ad","#e5e7eb","#00cfff"].map(c => (
                  <button
                    key={c}
                    onClick={() => onSettingsChange({ ...settings, smokeColor: c })}
                    style={{
                      background: c, width: 22, height: 22, borderRadius: "50%",
                      border: (settings.smokeColor ?? "#2c3138") === c ? "2px solid #fff" : "2px solid rgba(255,255,255,0.25)",
                      cursor: "pointer", flexShrink: 0,
                    }}
                    title={c}
                  />
                ))}
                <ColorField value={settings.smokeColor ?? "#2c3138"} onChange={v => onSettingsChange({ ...settings, smokeColor: v })} size={22} />
              </div>
            </div>

            {/* Molly color */}
            <div className="pt-1">
              <span className="text-radar-secondary text-sm block mb-2">Molly Color</span>
              <div className="flex items-center gap-2 flex-wrap">
                {["#ff6a00","#ffb000","#ff2d2d","#ff3df0","#a3ff00"].map(c => (
                  <button
                    key={c}
                    onClick={() => onSettingsChange({ ...settings, mollyColor: c })}
                    style={{
                      background: c, width: 22, height: 22, borderRadius: "50%",
                      border: (settings.mollyColor ?? "#ff6a00") === c ? "2px solid #fff" : "2px solid rgba(255,255,255,0.25)",
                      cursor: "pointer", flexShrink: 0,
                    }}
                    title={c}
                  />
                ))}
                <ColorField value={settings.mollyColor ?? "#ff6a00"} onChange={v => onSettingsChange({ ...settings, mollyColor: v })} size={22} />
              </div>
            </div>

            {/* Level marker color */}
            <div className="pt-1">
              <span className="text-radar-secondary text-sm block mb-2">Height Marker Color</span>
              <div className="flex items-center gap-2 flex-wrap">
                {["#ffffff","#ffdd00","#00cfff","#ff3df0","#a3ff00"].map(c => (
                  <button
                    key={c}
                    onClick={() => onSettingsChange({ ...settings, heightMarkerColor: c })}
                    style={{
                      background: c, width: 22, height: 22, borderRadius: "50%",
                      border: (settings.heightMarkerColor ?? "#ffffff") === c ? "2px solid #fff" : "2px solid rgba(255,255,255,0.25)",
                      cursor: "pointer", flexShrink: 0,
                    }}
                    title={c}
                  />
                ))}
                <ColorField value={settings.heightMarkerColor ?? "#ffffff"} onChange={v => onSettingsChange({ ...settings, heightMarkerColor: v })} size={22} />
              </div>
            </div>

            {/* Bomb color */}
            <div className="pt-1">
              <span className="text-radar-secondary text-sm block mb-2">Bomb Color</span>
              <div className="flex items-center gap-2 flex-wrap">
                {["#ff4500","#ffdd00","#ffffff","#00cfff","#c90b0b"].map(c => (
                  <button
                    key={c}
                    onClick={() => onSettingsChange({ ...settings, bombColor: c })}
                    style={{
                      background: c, width: 22, height: 22, borderRadius: "50%",
                      border: settings.bombColor === c ? "2px solid #fff" : "2px solid transparent",
                      cursor: "pointer", flexShrink: 0,
                    }}
                    title={c}
                  />
                ))}
                <ColorField value={settings.bombColor ?? "#ff4500"} onChange={v => onSettingsChange({ ...settings, bombColor: v })} size={22} />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SettingsButton;
