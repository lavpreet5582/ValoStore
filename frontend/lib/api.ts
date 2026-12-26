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

const API_URL = process.env.NEXT_PUBLIC_BUNDLED === "1" ? (typeof window === "undefined" ? "http://127.0.0.1:8000" : "") : process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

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

// ---------------------------------------------------------------------------
// Personal store / wishlist / settings API (JWT-authenticated)
// ---------------------------------------------------------------------------

export interface StoreOffer {
  skin_uuid: string;
  skin_name: string | null;
  weapon_name: string | null;
  display_icon: string | null;
  content_tier: string | null;
  original_price: number;
  discounted_price: number;
  discount_percentage: number;
  currency: string;
  expiration_time: string;
  source: string;
  entry_id?: string | null;
}

export interface StoreResponse {
  kind: string;
  provider: string;
  is_mock_data: boolean;
  rotation_id: string | null;
  offers: StoreOffer[];
}

export interface StoreEntry {
  id: string;
  skin_uuid: string;
  skin_name: string | null;
  weapon_name: string | null;
  display_icon: string | null;
  content_tier: string | null;
  original_price: number;
  discounted_price: number;
  discount_percentage: number;
  currency: string;
  market_type: string;
  rotation_id: string | null;
  expiration_time: string;
  source: string;
  note: string | null;
  created_at: string;
}

export interface StoreHistorySnapshot {
  id: string;
  user_id: string;
  market_type: string;
  rotation_id: string;
  provider: string;
  is_mock_data: boolean;
  offers: StoreOffer[];
  captured_at: string;
  expiration_time: string | null;
  version: number;
}

export interface StoreHistoryPage {
  items: StoreHistorySnapshot[];
  total: number;
  page: number;
  page_size: number;
}

export interface StoreHistoryQuery {
  market_type?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}

export interface StoreEntryInput {
  skin_uuid: string;
  skin_name?: string | null;
  weapon_name?: string | null;
  display_icon?: string | null;
  content_tier?: string | null;
  original_price: number;
  discounted_price: number;
  currency?: string;
  market_type?: "daily" | "night_market";
  expiration_time?: string | null;
  note?: string | null;
}

export interface WishlistItem {
  skin_uuid: string;
  skin_name: string | null;
  display_icon: string | null;
  content_tier: string | null;
  added_at: string;
  matched_in_entries: boolean;
}

export interface NotificationPreferences {
  wishlist_alerts: boolean;
  store_refresh: boolean;
  night_market: boolean;
  bundles: boolean;
  updated_at: string | null;
}

export interface VpPack {
  vp_amount: number;
  inr_price: number;
}

export interface UserSettings {
  vp_packs: VpPack[];
  currency: string;
  updated_at: string | null;
}

export interface WalletInfo {
  provider: string;
  vp_balance: number | null;
  currency: string;
  note: string | null;
}

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("valostore_token");
}

export function isAuthenticated(): boolean {
  return getAuthToken() !== null;
}

async function authedFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getAuthToken();
  if (!token) {
    throw new Error("Please log in to continue.");
  }
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (res.status === 401) {
    // Expired or invalid session — clear it and send the user to login.
    localStorage.removeItem("valostore_token");
    localStorage.removeItem("valostore_user");
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw new Error("Session expired — please log in again.");
  }
  if (res.status === 204) {
    return undefined as T;
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${res.status}`);
  }
  return res.json();
}

export function getDailyStore(): Promise<StoreResponse> {
  return authedFetch("/store/daily");
}

export function getNightMarket(): Promise<StoreResponse> {
  return authedFetch("/store/night-market");
}

export function getStoreBundles(): Promise<StoreResponse> {
  return authedFetch("/store/bundles");
}

export function getStoreHistory(
  query: StoreHistoryQuery = {}
): Promise<StoreHistoryPage> {
  const params = new URLSearchParams();
  if (query.market_type) params.set("market_type", query.market_type);
  if (query.date_from) params.set("date_from", query.date_from);
  if (query.date_to) params.set("date_to", query.date_to);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const qs = params.toString();
  return authedFetch(`/store/history${qs ? `?${qs}` : ""}`);
}

export function addStoreEntry(input: StoreEntryInput): Promise<StoreEntry> {
  return authedFetch("/store/entries", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function deleteStoreEntry(id: string): Promise<void> {
  return authedFetch(`/store/entries/${id}`, { method: "DELETE" });
}

export function getWallet(): Promise<WalletInfo> {
  return authedFetch("/store/wallet");
}

export function getWishlist(q?: string): Promise<WishlistItem[]> {
  const qs = q ? `?q=${encodeURIComponent(q)}` : "";
  return authedFetch(`/wishlist${qs}`);
}

export function addWishlistItem(item: {
  skin_uuid: string;
  skin_name?: string | null;
  display_icon?: string | null;
  content_tier?: string | null;
}): Promise<WishlistItem> {
  return authedFetch("/wishlist", {
    method: "POST",
    body: JSON.stringify(item),
  });
}

export function removeWishlistItem(skinUuid: string): Promise<void> {
  return authedFetch(`/wishlist/${encodeURIComponent(skinUuid)}`, {
    method: "DELETE",
  });
}

export function getNotificationPreferences(): Promise<NotificationPreferences> {
  return authedFetch("/notifications/preferences");
}

export function updateNotificationPreferences(
  prefs: Partial<Omit<NotificationPreferences, "updated_at">>
): Promise<NotificationPreferences> {
  return authedFetch("/notifications/preferences", {
    method: "PUT",
    body: JSON.stringify(prefs),
  });
}

export function getUserSettings(): Promise<UserSettings> {
  return authedFetch("/settings");
}

export function updateUserSettings(settings: {
  vp_packs?: VpPack[];
  currency?: string;
}): Promise<UserSettings> {
  return authedFetch("/settings", {
    method: "PUT",
    body: JSON.stringify(settings),
  });
}

export async function deleteAccount(password: string) {
  await authedFetch<void>("/auth/me", {
    method: "DELETE", body: JSON.stringify({ password }),
  });
  localStorage.removeItem("valostore_token");
  localStorage.removeItem("valostore_user");
  window.location.replace("/");
}
