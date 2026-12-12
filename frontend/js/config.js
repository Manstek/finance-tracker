// В Docker API доступен через тот же Nginx. Для локального http.server — порт 8000.
export const API_BASE = location.port === "5500"
  ? `${location.protocol}//${location.hostname}:8000/api/v1`
  : "/api/v1";
