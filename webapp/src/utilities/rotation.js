// Map rotation: quarter turns, clockwise, remembered per map in
// settings.mapRotation ({ de_mirage: 90 }).

export const normalizeRotation = (deg) => (((Math.round((Number(deg) || 0) / 90) * 90) % 360) + 360) % 360;

export const getRotation = (settings, mapName) => normalizeRotation(settings?.mapRotation?.[mapName]);

export const withRotation = (settings, mapName, deg) => ({
  ...settings,
  mapRotation: { ...settings.mapRotation, [mapName]: normalizeRotation(deg) },
});

// A spot on the turned square picture (fractions 0..1 from its top-left as seen
// on screen) -> the same spot on the unturned picture.
export const unrotate = (fx, fy, deg) => {
  switch (normalizeRotation(deg)) {
    case 90: return [fy, 1 - fx];
    case 180: return [1 - fx, 1 - fy];
    case 270: return [1 - fy, fx];
    default: return [fx, fy];
  }
};

// Put at the END of a marker's `transform` to keep its text the right way up on a
// turned map; Radar sets the variable.
export const UPRIGHT = "rotate(var(--map-unrotate, 0deg))";
