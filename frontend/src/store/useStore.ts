import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface VideoItem {
  dyn_id?: string;
  bvid?: string;
  aid?: number;
  cid?: number;

  title: string;
  cover: string;
  author: string;
  avatar: string;
  desc?: string;

  duration?: string;
  playCount?: string | number;
  danmaku?: string | number;
  likeCount?: string | number;
  commentCount?: string | number;
  shareCount?: string | number;
  pubTime?: string;
  isLiked?: boolean;
}

type FeedMode = 'dynamic' | 'favorites' | 'history';

interface AppState {
  mode: FeedMode;
  setMode: (mode: FeedMode) => void;
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      mode: 'dynamic',
      setMode: (mode) => set({ mode }),
    }),
    {
      name: 'dy2scroll-app',
    }
  )
)