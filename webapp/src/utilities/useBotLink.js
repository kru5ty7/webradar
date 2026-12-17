import { useCallback, useEffect, useRef, useState } from "react";
import { botUrl } from "./bot";

// Connects to the bot service (bot/src) if one is running. `plan` is its latest
// message, or null when it isn't there; the radar works the same without it.
export const useBotLink = () => {
  const [plan, setPlan] = useState(null);
  const wsRef = useRef(null);

  useEffect(() => {
    const url = botUrl(window.location.protocol, window.location.hostname);
    if (!url) return undefined;
    let alive = true;
    let retry = null;
    const connect = () => {
      if (!alive) return;
      const ws = new WebSocket(url);
      wsRef.current = ws;
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "plan") setPlan(msg);
        } catch { /* not for us */ }
      };
      ws.onclose = () => {
        setPlan(null);
        if (alive) retry = setTimeout(connect, 3000);
      };
    };
    connect();
    return () => {
      alive = false;
      clearTimeout(retry);
      wsRef.current?.close();
    };
  }, []);

  const send = useCallback((msg) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify(msg));
  }, []);
  const setTarget = useCallback((x, y) => send({ type: "set_target", x, y }), [send]);
  const clearTarget = useCallback(() => send({ type: "clear_target" }), [send]);

  return { plan, setTarget, clearTarget };
};
