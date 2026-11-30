export const API_BASE = `${process.env.REACT_APP_BACKEND_URL}/api`;
export const SERVER_URL = process.env.REACT_APP_BACKEND_URL || window.location.origin;
export const REPOSITORY_URL = process.env.REACT_APP_REPOSITORY_URL || "";
export const REPOSITORY_PUBLISHED = Boolean(REPOSITORY_URL) && !REPOSITORY_URL.includes("YOUR-ORG");

export const repoLink = (path = "") => `${REPOSITORY_URL.replace(/\/$/, "")}${path}`;
