import axios from 'axios';
import { useSettingsStore } from '../store/settingsStore';

const BASE_URL = '/dy2scroll/api';

const api = axios.create({ baseURL: BASE_URL });

// Attach session ID to every request
api.interceptors.request.use((config) => {
  const sessionId = localStorage.getItem('dy2scroll-session-id');
  if (sessionId) {
    config.headers['x-session-id'] = sessionId;
  }
  return config;
});

// ─── QR Login ─────────────────────────────────────────────────────
export const getQRCode = async () =>
  (await api.get('/bilibili/login/qrcode')).data;

export const pollQRCode = async (authCode: string) =>
  (await api.get(`/bilibili/login/poll?auth_code=${authCode}`)).data;

// ─── Dynamic Feed (gRPC) ─────────────────────────────────────────
export const getFeed = async (offset: string = '', feedType: string = 'video') =>
  (await api.get(`/bilibili/feed?offset=${offset}&feed_type=${feedType}`)).data;

// ─── Play URL (gRPC) ─────────────────────────────────────────────
export const getPlayUrl = async (aid: number, cid: number) => {
  const { defaultQuality, preferredCodec } = useSettingsStore.getState();

  const qualityMap: Record<string, number> = {
    'auto': 116, '4k': 120, '1080p': 80, '720p': 64, '480p': 32, '360p': 16,
  };
  const codecMap: Record<string, number> = {
    'avc': 0, 'hevc': 2, 'av1': 3,
  };

  const qn = qualityMap[defaultQuality] || 116;
  const preferCodec = codecMap[preferredCodec] || 2;

  return (await api.get(`/bilibili/playurl?aid=${aid}&cid=${cid}&qn=${qn}&fnval=4048&prefer_codec=${preferCodec}`)).data;
};

// ─── Stream Proxy ─────────────────────────────────────────────────
export const getStreamUrl = (url: string) =>
  `${BASE_URL}/bilibili/proxy/stream?url=${encodeURIComponent(url)}`;

// ─── Like / Unlike (gRPC) ─────────────────────────────────────────
export const likeDynamic = async (dynId: string, up: boolean = true) =>
  (await api.post('/bilibili/like', { dyn_id: dynId, up })).data;

// ─── Favorites (SQLite) ──────────────────────────────────────────
export const getFavorites = async () =>
  (await api.get('/favorites')).data;

export const addFavorite = async (item: {
  bvid: string; aid?: number; cid?: number;
  title: string; cover: string; author: string; avatar: string;
}) => (await api.post('/favorites', item)).data;

export const removeFavorite = async (bvid: string) =>
  (await api.delete(`/favorites/${bvid}`)).data;

export const checkFavorite = async (bvid: string) =>
  (await api.get(`/favorites/check/${bvid}`)).data;

// ─── History (SQLite) ────────────────────────────────────────────
export const getHistory = async (limit: number = 50) =>
  (await api.get(`/history?limit=${limit}`)).data;

export const addToHistory = async (
  bvid: string, title: string, cover: string,
  author: string, avatar: string
) => (await api.post('/history', { bvid, title, cover, author, avatar })).data;

// ─── Session ─────────────────────────────────────────────────────
export const validateSession = async (sessionId: string) =>
  (await api.get(`/session/${sessionId}/validate`)).data;
