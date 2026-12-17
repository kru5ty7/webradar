import { useMemo, useState } from "react";
import { getRadarPosition, getHeightRelation, isLowerLevel } from "../utilities/utilities";
import { getRadarView, isShown } from "../utilities/rooms";
import { radarToWorld } from "../utilities/bot";
import { getRotation, unrotate } from "../utilities/rotation";
import BotLayer, { BotStatus } from "./BotLayer";
import Player from "./player";
import Bomb from "./bomb";
import GrenadeLayer from "./GrenadeLayer";
import CalloutLayer from "./CalloutLayer";
import DroppedItemLayer from "./DroppedItemLayer";

const Radar = ({
  playerArray,
  radarImage,
  mapData,
  localTeam,
  averageLatency,
  bombData,
  grenades,
  dropped,
  settings,
  bot
}) => {
  // Callback ref — triggers a re-render when the img element mounts,
  // so child components receive the actual DOM element (not null).
  const [imgEl, setRadarImageEl] = useState(undefined);

  // Layers measure the image to place themselves. Zoom is a CSS transform on the
  // wrapper, which would scale getBoundingClientRect(), so they get the
  // untransformed layout size instead.
  const radarImageEl = useMemo(() => {
    if (!imgEl) return undefined;
    const size = () => ({ width: imgEl.offsetWidth, height: imgEl.offsetHeight });
    return {
      get offsetWidth() { return imgEl.offsetWidth; },
      get offsetHeight() { return imgEl.offsetHeight; },
      getBoundingClientRect: size,
    };
  }, [imgEl]);

  // Maps made of arenas (Rush) draw only the one being played, and nothing
  // outside it. Other maps come back unchanged.
  const view = getRadarView(mapData, playerArray);
  const viewData = view.mapData;
  const roomKey = view.room?.name ?? "";
  const shown = (pos) => isShown(view.room, pos);

  // Show the level the local player is on; players above / below you get a ▲/▼ marker (see Player).
  const local = playerArray.find((p) => p.m_is_local);
  const lower = isLowerLevel(viewData, local?.m_position?.z);
  const radarSrc = radarImage.replace(/radar\.png$/, lower ? "radar_lower.png" : view.image);

  const zoom = Math.max(1, settings?.zoom ?? 1);
  const follow = settings?.followMe ?? false;
  const me = follow ? playerArray.find((p) => p.m_is_local && !p.m_is_dead && shown(p.m_position)) : null;
  const w = imgEl?.offsetWidth ?? 0;
  const h = imgEl?.offsetHeight ?? 0;

  // Zoom around the middle of the map, or keep the local player centred when
  // following. Clamped so the map edge never leaves the frame.
  let tx = (w - w * zoom) / 2;
  let ty = (h - h * zoom) / 2;
  if (me && w > 0 && viewData) {
    const pos = getRadarPosition(viewData, me.m_position);
    tx = w / 2 - pos.x * w * zoom;
    ty = h / 2 - pos.y * h * zoom;
  }
  tx = Math.min(0, Math.max(w - w * zoom, tx));
  ty = Math.min(0, Math.max(h - h * zoom, ty));
  const zoomed = zoom > 1;
  // Turned about the middle, outside the zoom layer: zoom, Follow Me and every
  // marker keep working in unturned map coordinates.
  const rotation = getRotation(settings, mapData?.name);

  // Shift+click sends the bot to that spot, Shift+right-click calls it off.
  const onBotClick = (e) => {
    if (!bot || !e.shiftKey || !imgEl) return;
    const rect = imgEl.getBoundingClientRect();   // follows zoom and quarter turns
    const [fx, fy] = unrotate((e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height, rotation);
    if (fx < 0 || fx > 1 || fy < 0 || fy > 1) return;
    e.preventDefault();
    if (e.type === "contextmenu") bot.clearTarget();
    else bot.setTarget(...Object.values(radarToWorld(viewData, fx, fy)));
  };

  return (
    <div id="radar" className="relative h-full aspect-square" style={{ overflow: zoomed ? "hidden" : "visible" }}
      onClick={onBotClick} onContextMenu={onBotClick}>
      <div
        style={{
          position: "absolute", inset: 0, transformOrigin: "50% 50%",
          transform: rotation ? `rotate(${rotation}deg)` : "none",
          "--map-unrotate": `${-rotation}deg`,
        }}
      >
      <div
        style={{
          position: "absolute", inset: 0, transformOrigin: "0 0",
          transform: zoomed ? `translate(${tx}px, ${ty}px) scale(${zoom})` : "none",
          transition: "transform 150ms linear",
        }}
      >
      <img ref={setRadarImageEl} className="w-full h-auto" src={radarSrc} />

      <CalloutLayer
        mapName={mapData?.name}
        width={w}
        height={h}
        enabled={settings?.showCallouts ?? true}
      />

      <BotLayer plan={bot?.plan} mapData={viewData} radarImage={radarImageEl} />

      {/* Keyed by arena: a new one starts fresh instead of reusing death spots
          or sliding dots across from the old coordinates. */}
      {playerArray.filter((player) => shown(player.m_position)).map((player) => (
        <Player
          key={`${roomKey}:${player.m_idx}`}
          playerData={player}
          mapData={viewData}
          radarImage={radarImageEl}
          localTeam={localTeam}
          averageLatency={averageLatency}
          settings={settings}
          heightMarker={getHeightRelation(viewData, player, local, settings?.heightMarkerThreshold ?? 48)}
        />
      ))}

      {bombData && bombData.x !== undefined && shown(bombData) && (
        <Bomb
          key={roomKey}
          bombData={bombData}
          mapData={viewData}
          radarImage={radarImageEl}
          localTeam={localTeam}
          averageLatency={averageLatency}
          settings={settings}
        />
      )}

      <GrenadeLayer
        grenades={grenades?.filter(shown)}
        mapData={viewData}
        radarImage={radarImageEl}
        settings={settings}
      />

      <DroppedItemLayer
        items={dropped?.filter(shown)}
        mapData={viewData}
        radarImage={radarImageEl}
        settings={settings}
      />
      </div>
      </div>
      <BotStatus plan={bot?.plan} mapData={viewData} />
    </div>
  );
};

export default Radar;

