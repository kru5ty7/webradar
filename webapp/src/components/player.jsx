import { useRef, useState, useEffect } from "react";
import { getRadarPosition, playerColors } from "../utilities/utilities";
import { UPRIGHT } from "../utilities/rotation";


let playerRotations = [];
const calculatePlayerRotation = (playerData) => {
  const playerViewAngle = 270 - playerData.m_eye_angle;
  const idx = playerData.m_idx;

  playerRotations[idx] = (playerRotations[idx] || 0) % 360;
  playerRotations[idx] +=
    ((playerViewAngle - playerRotations[idx] + 540) % 360) - 180;

  return playerRotations[idx];
};

const Player = ({ playerData, mapData, radarImage, localTeam, averageLatency, settings, heightMarker }) => {
  const [lastKnownPosition, setLastKnownPosition] = useState(null);
  const radarPosition = getRadarPosition(mapData, playerData.m_position) || { x: 0, y: 0 };
  const invalidPosition = radarPosition.x <= 0 && radarPosition.y <= 0;

  const playerRef = useRef();
  const playerBounding = (playerRef.current &&
    { width: playerRef.current.offsetWidth, height: playerRef.current.offsetHeight }) || { width: 0, height: 0 };
  const playerRotation = calculatePlayerRotation(playerData);

  const radarImageBounding = (radarImage !== undefined &&
    radarImage.getBoundingClientRect()) || { width: 0, height: 0 };

  // Size relative to radar image width so it looks right in both browser and small overlay.
  // Falls back to 8px until the image element is measured.
  const radarW = radarImageBounding.width > 0 ? radarImageBounding.width : 0;
  const baseSize = radarW > 0 ? radarW * 0.025 : 8;
  const scaledSize = baseSize * (settings.dotSize ?? 1);

  // Store the last known position when the player dies
  useEffect(() => {
    if (playerData.m_is_dead) {
      if (!lastKnownPosition) {
        setLastKnownPosition(radarPosition);
      }
    } else {
      setLastKnownPosition(null);
    }
  }, [playerData.m_is_dead, radarPosition, lastKnownPosition]);

  const effectivePosition = playerData.m_is_dead ? lastKnownPosition || { x: 0, y: 0 } : radarPosition;

  const radarImageTranslation = {
    x: radarImageBounding.width * effectivePosition.x - playerBounding.width * 0.5,
    y: radarImageBounding.height * effectivePosition.y - playerBounding.height * 0.5,
  };

  // When death cross is disabled, hide dead players entirely
  const showDeathCross = settings.showDeathCross ?? true;
  if (playerData.m_is_dead && !showDeathCross) return null;

  // "Show Allies" off: only enemies (and your own dot, as a reference point)
  const isAlly = playerData.m_team == localTeam;
  if (isAlly && !playerData.m_is_local && !(settings.showAllies ?? true)) return null;

  return (
    <div
      className={`absolute left-0 top-0`}
      ref={playerRef}
      style={{
        width: `${scaledSize}px`,
        height: `${scaledSize}px`,
        transform: `translate(${radarImageTranslation.x}px, ${radarImageTranslation.y}px)`,
        transition: `transform ${averageLatency}ms linear`,
        zIndex: `${(playerData.m_is_dead && `0`) || `1`}`,
      }}
    >
      {/* Name and marker stay upright and above the dot however the map is turned. */}
      <div className="absolute inset-0" style={{ transform: UPRIGHT, zIndex: 10, pointerEvents: "none" }}>
        {/* Name above the dot — outside masked/rotating container. Enemies and
            teammates (you included) have separate toggles. */}
        {(isAlly
          ? (settings.showAllyNames ?? false)
          : (settings.showEnemyNames ?? true)) && (
          <div className="absolute bottom-full left-1/2 -translate-x-1/2 -translate-y-1 text-center" style={{ whiteSpace: "nowrap", zIndex: 10 }}>
            <span className="text-xs text-white" style={{ textShadow: "0 0 3px #000, 0 0 3px #000" }}>
              {playerData.m_name}
            </span>
          </div>
        )}

        {/* Stacked maps: ▲ / ▼ when this player is higher / lower than you (other level, boost, high ground); ally / enemy toggles. */}
        {heightMarker && !playerData.m_is_dead && (isAlly ? (settings.showAllyHeightMarker ?? true) : (settings.showEnemyHeightMarker ?? true)) && (
          <div
            className="absolute"
            style={{
              left: "100%", top: 0, transform: "translate(-20%, -70%)",
              fontSize: `${scaledSize * 0.9 * (settings.heightMarkerScale ?? 1)}px`,
              lineHeight: 1, fontWeight: 700, pointerEvents: "none", zIndex: 10,
              color: settings.heightMarkerColor ?? "#ffffff",
              textShadow: "0 0 2px #000, 0 0 2px #000, 0 0 3px #000",
            }}
          >
            {heightMarker === "above" ? "▲" : "▼"}
          </div>
        )}
      </div>

      {/* Rotating container — WebkitMask lives here for death cross */}
      <div
        style={{
          transform: playerData.m_is_dead ? UPRIGHT : `rotate(${playerRotation}deg)`,
          width: `${scaledSize}px`,
          height: `${scaledSize}px`,
          transition: `transform ${averageLatency}ms linear`,
          opacity: `${(playerData.m_is_dead && `0.8`) || (invalidPosition && `0`) || `1`}`,
          WebkitMask: `${(playerData.m_is_dead && showDeathCross && `url('./assets/icons/icon-enemy-death_png.png') no-repeat center / contain`) || `none`}`,
        }}
      >
        {/* Player dot */}
        <div
          className={`w-full h-full rounded-[50%_50%_50%_0%] rotate-[315deg]`}
          style={{
            backgroundColor: playerData.m_team == localTeam ? `#4ade80` : `#ef4444`,
            opacity: `${(playerData.m_is_dead && `0.8`) || (invalidPosition && `0`) || `1`}`,
            border: playerData.m_team == localTeam ? `2px solid #22c55e` : `2px solid #dc2626`,
            // box-shadow follows the rounded shape like drop-shadow did, without a filter pass per dot
            boxShadow: `0 0 4px ${playerData.m_team == localTeam ? `#4ade80` : `#ef4444`}`,
          }}
        />

        {/* View cone (kept exactly as it was) */}
        {settings.showViewCones && !playerData.m_is_dead && (
          <div
            className="absolute bg-white opacity-30"
            style={{
              left: "50%", top: "50%",
              width: `${scaledSize * 1.5}px`,
              height: `${scaledSize * 3}px`,
              transform: `translate(-50%, 0%)`,
              clipPath: "polygon(50% 0%, 0% 100%, 100% 100%)",
            }}
          />
        )}
      </div>
    </div>
  );
};

export default Player;