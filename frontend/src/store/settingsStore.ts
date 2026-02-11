import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export type VideoQuality = 'auto' | '4k' | '1080p' | '720p' | '480p' | '360p';
export type VideoCodec = 'avc' | 'hevc' | 'av1';
export type PlaybackMode = 'auto-next' | 'pause-on-end' | 'loop';

interface SettingsState {
    defaultQuality: VideoQuality;
    preferredCodec: VideoCodec;
    autoPlay: boolean;
    defaultMuted: boolean;
    playbackMode: PlaybackMode;
    showStats: boolean;

    setDefaultQuality: (quality: VideoQuality) => void;
    setPreferredCodec: (codec: VideoCodec) => void;
    setAutoPlay: (autoPlay: boolean) => void;
    setDefaultMuted: (muted: boolean) => void;
    setPlaybackMode: (mode: PlaybackMode) => void;
    setShowStats: (show: boolean) => void;
}

export const useSettingsStore = create<SettingsState>()(
    persist(
        (set) => ({
            defaultQuality: 'auto',
            preferredCodec: 'hevc',
            autoPlay: true,
            defaultMuted: false,
            playbackMode: 'loop',
            showStats: false,

            setDefaultQuality: (quality) => set({ defaultQuality: quality }),
            setPreferredCodec: (codec) => set({ preferredCodec: codec }),
            setAutoPlay: (autoPlay) => set({ autoPlay }),
            setDefaultMuted: (muted) => set({ defaultMuted: muted }),
            setPlaybackMode: (mode) => set({ playbackMode: mode }),
            setShowStats: (show) => set({ showStats: show }),
        }),
        {
            name: 'dy2scroll-settings',
        }
    )
);
