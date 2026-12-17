// The bot (bot/src) runs next to the helper and serves a plan on its own port.
export const BOT_PORT = 22007;

// The page's own host, so it matches what the bot checks. Only plain http: the bot
// does not listen on a secure or tunnelled address.
export const botUrl = (protocol, hostname) =>
  protocol === "http:" ? `ws://${hostname}:${BOT_PORT}/cs2_bot` : null;

// A spot on the radar picture (fractions 0..1 from its top-left) in world units;
// the inverse of getRadarPosition.
export const radarToWorld = (mapData, fx, fy) => ({
  x: mapData.x + fx * 1024 * mapData.scale,
  y: mapData.y - fy * 1024 * mapData.scale,
});
