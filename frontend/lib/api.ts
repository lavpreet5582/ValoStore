export interface Item {
  id: string;
  name: string;
  price: number;
  [key: string]: unknown;
}

export interface ValorantContentTier {
  uuid: string;
  displayName: string | null;
  devName: string | null;
  displayIcon: string | null;
  estimatedPriceVp: number | null;
}

export interface ValorantSkin {
  uuid: string;
  displayName: string | null;
  contentTierUuid: string | null;
  contentTier?: ValorantContentTier | null;
  displayIcon: string | null;
  themeUuid: string | null;
  [key: string]: unknown;
}

export interface ValorantSkinDetail extends ValorantSkin {
  wallpaper: string | null;
  chromas: {
    uuid: string;
    displayName: string | null;
    swatch: string | null;
    fullRender: string | null;
    streamedVideo: string | null;
  }[];
  levels: {
    uuid: string;
    displayName: string | null;
    displayIcon: string | null;
    streamedVideo: string | null;
  }[];
}

export interface ValorantWeapon {
  uuid: string;
  displayName: string | null;
  category: string | null;
  displayIcon: string | null;
  skins: ValorantSkin[];
}

export interface ValorantMatch {
  matchId: string;
  mapId: string | null;
  gameMode: string | null;
  queueId: string | null;
  gameStartMillis: number | null;
  agent: string | null;
  kills: number | null;
  deaths: number | null;
  assists: number | null;
  score: number | null;
  won: boolean;
}

export interface ValorantPlayer {
  gameName: string;
  tagLine: string;
  puuid: string;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function getItems(): Promise<Item[]> {
  const res = await fetch(`${API_URL}/api/v1/items/`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`Failed to fetch items: ${res.status}`);
  }
  return res.json();
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: { id: string; email: string };
}

export async function register(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Registration failed: ${res.status}`);
  }
  return res.json();
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Login failed: ${res.status}`);
  }
  return res.json();
}

export async function getValorantSkins(): Promise<ValorantSkin[]> {
  const res = await fetch(`${API_URL}/api/v1/valorant/skins`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to fetch skins: ${res.status}`);
  }
  return res.json();
}

export async function getValorantWeapons(): Promise<ValorantWeapon[]> {
  const res = await fetch(`${API_URL}/api/v1/valorant/weapons`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to fetch weapons: ${res.status}`);
  }
  return res.json();
}

export async function getValorantSkin(
  uuid: string
): Promise<ValorantSkinDetail> {
  const res = await fetch(`${API_URL}/api/v1/valorant/skins/${uuid}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to fetch skin: ${res.status}`);
  }
  return res.json();
}

export async function getValorantPlayer(riotId: string): Promise<ValorantPlayer> {
  const res = await fetch(
    `${API_URL}/api/v1/valorant/player?riot_id=${encodeURIComponent(riotId)}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${res.status}`);
  }
  return res.json();
}

export async function getValorantMatches(
  riotId: string,
  count = 5
): Promise<{ puuid: string; matches: ValorantMatch[] }> {
  const res = await fetch(
    `${API_URL}/api/v1/valorant/matches?riot_id=${encodeURIComponent(riotId)}&count=${count}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${res.status}`);
  }
  return res.json();
}
