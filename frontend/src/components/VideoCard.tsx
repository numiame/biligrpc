import { useEffect, useState, useRef } from 'react';
import { useInView } from 'react-intersection-observer';
import { VideoItem } from '../store/useStore';
import { getPlayUrl, getStreamUrl, addToHistory, likeDynamic, addFavorite, checkFavorite } from '../api/client';
import { Heart, MessageCircle, Share2, Star, Volume2, VolumeX, Loader2, AlertCircle } from 'lucide-react';
import { useSettingsStore } from '../store/settingsStore';

export function VideoCard({ item }: { item: VideoItem }) {
    const { ref, inView } = useInView({ threshold: 0.6 });
    const [videoUrl, setVideoUrl] = useState<string | null>(null);
    const [audioUrl, setAudioUrl] = useState<string | null>(null);
    const { defaultMuted, playbackMode } = useSettingsStore();
    const [isMuted, setIsMuted] = useState(defaultMuted);
    const [progress, setProgress] = useState(0);
    const [videoError, setVideoError] = useState(false);
    const [isPaused, setIsPaused] = useState(false);
    const [currentResolution, setCurrentResolution] = useState<string>('Loading...');
    const [currentCodec, setCurrentCodec] = useState<string>('');
    const [loadingTimeout, setLoadingTimeout] = useState(false);
    const [isLiked, setIsLiked] = useState(item.isLiked || false);
    const [likeCount, setLikeCount] = useState<number>(Number(item.likeCount) || 0);
    const [isFavorite, setIsFavorite] = useState(false);
    const videoRef = useRef<HTMLVideoElement>(null);
    const audioRef = useRef<HTMLAudioElement>(null);
    const loadingTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    const bvid = item.bvid || '';
    const aid = item.aid || 0;

    const [currentTime, setCurrentTime] = useState(0);
    const [duration, setDuration] = useState(0);

    const handleTimeUpdate = () => {
        if (videoRef.current) {
            const current = videoRef.current.currentTime;
            const total = videoRef.current.duration;
            const currentProgress = (current / total) * 100;
            setProgress(currentProgress);
            setCurrentTime(current);
            setDuration(total || 0);

            // Sync audio
            if (audioRef.current && Math.abs(audioRef.current.currentTime - videoRef.current.currentTime) > 0.3) {
                audioRef.current.currentTime = videoRef.current.currentTime;
            }
        }
    };

    const formatTime = (seconds: number) => {
        if (!seconds || isNaN(seconds)) return "00:00";
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    };

    const handleVideoError = () => {
        console.error("Video playback error", videoRef.current?.error);
        setVideoError(true);
    };

    // Check favorite status
    useEffect(() => {
        if (bvid) {
            checkFavorite(bvid).then(res => setIsFavorite(res.is_favorite)).catch(() => { });
        }
    }, [bvid]);

    useEffect(() => {
        let mounted = true;

        if (loadingTimeoutRef.current) {
            clearTimeout(loadingTimeoutRef.current);
            loadingTimeoutRef.current = null;
        }

        if (inView && !videoUrl && (bvid || aid) && !loadingTimeout) {
            setVideoError(false);

            loadingTimeoutRef.current = setTimeout(() => {
                if (mounted && !videoUrl) {
                    setLoadingTimeout(true);
                }
            }, 15000);

            const loadVideo = async () => {
                try {
                    let videoCid = item.cid || 0;
                    let videoAid = aid;

                    // If we have bvid but no aid/cid, we need to get them
                    // The feed should always provide aid/cid from gRPC
                    if (!videoCid && !videoAid) {
                        console.warn("No aid/cid available for", bvid);
                        return;
                    }

                    const playRes = await getPlayUrl(videoAid, videoCid);
                    if (playRes.error) {
                        console.error("PlayURL error:", playRes.error);
                        if (mounted) setVideoError(true);
                        return;
                    }

                    // Find best video stream based on settings
                    const streams = playRes.streams || [];
                    const { defaultQuality, preferredCodec } = useSettingsStore.getState();

                    const qualityMap: Record<string, number> = {
                        'auto': 116, '4k': 120, '1080p': 80, '720p': 64, '480p': 32, '360p': 16
                    };
                    const codecMap: Record<string, number> = {
                        'avc': 7, 'hevc': 12, 'av1': 13
                    };

                    const targetQuality = qualityMap[defaultQuality] || 116;
                    const targetCodec = codecMap[preferredCodec] || 7;

                    // Sort streams by quality desc
                    streams.sort((a: any, b: any) => (b.quality || 0) - (a.quality || 0));

                    let bestStream = streams.find((s: any) =>
                        s.dash_video &&
                        (defaultQuality === 'auto' || s.quality <= targetQuality) &&
                        s.dash_video.codecid === targetCodec
                    );

                    // Fallback: try same quality, any codec
                    if (!bestStream) {
                        bestStream = streams.find((s: any) =>
                            s.dash_video &&
                            (defaultQuality === 'auto' || s.quality <= targetQuality)
                        );
                    }

                    // Fallback: try any stream
                    if (!bestStream) {
                        bestStream = streams.find((s: any) => s.dash_video) || streams[0];
                    }

                    if (bestStream?.dash_video) {
                        const streamUrl = bestStream.dash_video.base_url;
                        const quality = bestStream.quality || 0;
                        const displayQualityMap: Record<number, string> = {
                            120: '4K', 116: '1080P60', 112: '1080P+',
                            80: '1080P', 74: '720P60', 64: '720P',
                            32: '480P', 16: '360P',
                        };
                        const codec = bestStream.dash_video.codecid;
                        const displayCodecMap: Record<number, string> = {
                            7: 'H.264', 12: 'H.265', 13: 'AV1',
                        };

                        if (mounted) {
                            if (loadingTimeoutRef.current) {
                                clearTimeout(loadingTimeoutRef.current);
                                loadingTimeoutRef.current = null;
                            }
                            setVideoUrl(getStreamUrl(streamUrl));
                            setCurrentResolution(displayQualityMap[quality] || `${quality}P`);
                            setCurrentCodec(displayCodecMap[codec] || `Codec ${codec}`);

                            setLoadingTimeout(false);

                            // Find best audio stream
                            const audioStreams = playRes.dash_audio || [];
                            if (audioStreams.length > 0) {
                                // Pick highest bandwidth audio
                                const bestAudio = audioStreams.reduce((a: any, b: any) =>
                                    (a.bandwidth || 0) > (b.bandwidth || 0) ? a : b
                                );
                                if (bestAudio.base_url) {
                                    setAudioUrl(getStreamUrl(bestAudio.base_url));
                                }
                            }

                            // Add to history
                            addToHistory(bvid, item.title, item.cover, item.author, item.avatar || "").catch(console.error);
                        }
                    }
                } catch (e) {
                    console.error("Failed to load video", e);
                }
            };

            const debounceTimer = setTimeout(() => {
                if (mounted) loadVideo();
            }, 500);

            return () => {
                mounted = false;
                clearTimeout(debounceTimer);
                if (loadingTimeoutRef.current) {
                    clearTimeout(loadingTimeoutRef.current);
                }
            };
        } else if (!inView && videoUrl) {
            setVideoUrl(null);
            setAudioUrl(null);

            setLoadingTimeout(false);
        }
    }, [inView, bvid, aid, videoUrl, item.cid, item.title, item.cover, item.author, loadingTimeout]);

    // Play/pause sync for video + audio
    useEffect(() => {
        if (videoRef.current) {
            if (inView && videoUrl) {
                videoRef.current.muted = isMuted;
                const playPromise = videoRef.current.play();
                if (playPromise !== undefined) {
                    playPromise.then(() => {
                        setIsPaused(false);
                        // Start audio
                        if (audioRef.current) {
                            audioRef.current.muted = isMuted;
                            audioRef.current.currentTime = videoRef.current!.currentTime;
                            audioRef.current.play().catch(() => { });
                        }
                    }).catch(() => {
                        setIsPaused(true);
                    });
                }
            } else {
                videoRef.current.pause();
                audioRef.current?.pause();
                setIsPaused(true);
            }
        }
    }, [inView, videoUrl]);

    useEffect(() => {
        if (videoRef.current) videoRef.current.muted = true; // Video track is always muted (audio from separate track)
        if (audioRef.current) audioRef.current.muted = isMuted;
    }, [isMuted]);

    const handleVideoEnded = () => {
        if (playbackMode === 'loop') {
            if (videoRef.current) {
                videoRef.current.currentTime = 0;
                videoRef.current.play();
            }
            if (audioRef.current) {
                audioRef.current.currentTime = 0;
                audioRef.current.play().catch(() => { });
            }
        } else if (playbackMode === 'pause-on-end') {
            setIsPaused(true);
        }
    };

    const handlePlay = () => setIsPaused(false);
    const handlePause = () => setIsPaused(true);

    const handleLike = async (e: React.MouseEvent) => {
        e.stopPropagation();
        if (!item.dyn_id) return;
        const newLiked = !isLiked;
        setIsLiked(newLiked);
        setLikeCount(prev => newLiked ? prev + 1 : Math.max(0, prev - 1));
        try {
            await likeDynamic(item.dyn_id, newLiked);
        } catch {
            // Revert on error
            setIsLiked(!newLiked);
            setLikeCount(prev => newLiked ? Math.max(0, prev - 1) : prev + 1);
        }
    };

    const handleFavorite = async (e: React.MouseEvent) => {
        e.stopPropagation();
        try {
            await addFavorite({
                bvid,
                aid: item.aid,
                cid: item.cid,
                title: item.title,
                cover: item.cover,
                author: item.author,
                avatar: item.avatar,
            });
            setIsFavorite(true);
        } catch (err) {
            console.error(err);
        }
    };

    const toggleMute = (e: React.MouseEvent) => {
        e.stopPropagation();
        setIsMuted(!isMuted);
    };

    const togglePlayPause = () => {
        if (videoRef.current) {
            if (videoRef.current.paused) {
                videoRef.current.play();
                audioRef.current?.play().catch(() => { });
            } else {
                videoRef.current.pause();
                audioRef.current?.pause();
            }
        }
    };

    const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
        if (!videoRef.current) return;
        const rect = e.currentTarget.getBoundingClientRect();
        const percentage = (e.clientX - rect.left) / rect.width;
        const newTime = percentage * videoRef.current.duration;
        if (!isNaN(newTime)) {
            videoRef.current.currentTime = newTime;
            if (audioRef.current) audioRef.current.currentTime = newTime;
        }
    };

    const retryLoading = (e: React.MouseEvent) => {
        e.stopPropagation();
        setLoadingTimeout(false);
        setVideoError(false);
        setVideoUrl(null);
    };

    return (
        <div ref={ref} className="h-full w-full relative bg-black flex items-center justify-center snap-start">
            {videoUrl && !videoError ? (
                <div className="relative h-full w-full flex items-center justify-center">
                    <video
                        ref={videoRef}
                        src={videoUrl}
                        className="h-full w-full object-contain"
                        loop={playbackMode === 'loop'}
                        playsInline
                        muted
                        controls={false}
                        onTimeUpdate={handleTimeUpdate}
                        onError={handleVideoError}
                        onEnded={handleVideoEnded}
                        onPlay={handlePlay}
                        onPause={handlePause}
                        onClick={togglePlayPause}
                    />
                    {/* Hidden audio element for DASH audio */}
                    {audioUrl && (
                        <audio
                            ref={audioRef}
                            src={audioUrl}
                            loop={playbackMode === 'loop'}
                        />
                    )}

                    {/* Resolution + Codec */}
                    {/* Resolution + Codec */}
                    <div className="absolute top-14 left-4 z-20 bg-black/20 backdrop-blur-sm px-2 py-1 rounded-lg text-white text-xs font-medium border border-white/5">
                        <div className="flex flex-col items-start gap-0.5">
                            <div className="text-white/90">{currentResolution}</div>
                            {currentCodec && <div className="text-white/70 text-[10px]">{currentCodec}</div>}
                        </div>
                    </div>

                    {/* Pause Indicator */}
                    {isPaused && (
                        <div className="absolute inset-0 flex items-center justify-center z-10 pointer-events-none">
                            <div className="bg-black/50 backdrop-blur-sm rounded-full p-6">
                                <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="white" stroke="white" strokeWidth="2">
                                    <polygon points="5 3 19 12 5 21 5 3"></polygon>
                                </svg>
                            </div>
                        </div>
                    )}

                    {/* Progress Bar */}
                    <div
                        className="absolute bottom-0 left-0 w-full h-2 bg-white/10 z-30 cursor-pointer hover:h-3 transition-all group"
                        onClick={handleProgressClick}
                    >
                        <div
                            className="h-full bg-gradient-to-r from-pink-500 to-blue-500 transition-all duration-100 ease-linear"
                            style={{ width: `${progress}%` }}
                        />
                        {/* Time Display */}
                        <div className="absolute left-2 bottom-4 text-white text-xs font-medium drop-shadow-md bg-black/30 px-2 py-0.5 rounded backdrop-blur-sm pointer-events-none">
                            {formatTime(currentTime)} / {formatTime(duration)}
                        </div>
                    </div>
                </div>
            ) : (
                <div className="absolute inset-0 flex flex-col items-center justify-center bg-zinc-900">
                    <img src={item.cover} className="w-full h-full object-cover opacity-50 blur-sm absolute" referrerPolicy="no-referrer" />
                    <div className="z-10 flex flex-col items-center gap-3">
                        {loadingTimeout ? (
                            <>
                                <AlertCircle className="w-10 h-10 text-red-500" />
                                <span className="text-white font-bold">加载超时</span>
                                <button onClick={retryLoading} className="px-4 py-2 bg-white/10 hover:bg-white/20 rounded-full text-sm text-white transition-colors backdrop-blur-md border border-white/10">
                                    重试
                                </button>
                            </>
                        ) : videoError ? (
                            <>
                                <AlertCircle className="w-10 h-10 text-red-500" />
                                <span className="text-white font-bold">播放错误</span>
                                <button onClick={retryLoading} className="px-4 py-2 bg-white/10 hover:bg-white/20 rounded-full text-sm text-white transition-colors backdrop-blur-md border border-white/10">
                                    重试
                                </button>
                            </>
                        ) : (
                            <>
                                <Loader2 className="w-8 h-8 text-white animate-spin" />
                                <span className="text-white font-medium text-sm">加载中...</span>
                            </>
                        )}
                    </div>
                </div>
            )}

            {/* Overlay UI */}
            <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/80 to-transparent pt-20 pointer-events-none">
                <h2 className="text-white font-bold text-lg mb-1 drop-shadow-md">{item.title}</h2>
                <div className="flex flex-col gap-1 mb-2">
                    {item.pubTime && <span className="text-zinc-300 text-xs drop-shadow-md">{item.pubTime}</span>}
                    {item.playCount && <span className="text-zinc-400 text-[10px] drop-shadow-md">{item.playCount} 播放</span>}
                </div>
                {item.duration && <span className="text-zinc-400 text-[10px] drop-shadow-md">{item.duration}</span>}
                <div className="flex items-center gap-2 mb-4 mt-2">
                    <div className="w-8 h-8 rounded-full bg-zinc-700 overflow-hidden border border-white/20">
                        <img
                            src={item.avatar || 'https://i0.hdslb.com/bfs/face/member/noface.jpg'}
                            alt=""
                            className="w-full h-full object-cover"
                            referrerPolicy="no-referrer"
                            onError={(e) => {
                                e.currentTarget.src = 'https://i0.hdslb.com/bfs/face/member/noface.jpg';
                            }}
                        />
                    </div>
                    <span className="text-white text-sm font-medium drop-shadow-md">{item.author}</span>
                </div>
            </div>

            {/* Right Sidebar Actions */}
            <div className="absolute right-2 bottom-24 flex flex-col gap-6 items-center z-10 pointer-events-auto">
                <button className="flex flex-col items-center gap-1 group" onClick={handleLike}>
                    <div className={`w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-sm transition-colors ${isLiked ? 'bg-red-500/80' : 'bg-zinc-800/60 group-hover:bg-zinc-700/60'}`}>
                        <Heart className={`w-6 h-6 ${isLiked ? 'text-white fill-white' : 'text-white'}`} />
                    </div>
                    <span className="text-xs text-white font-medium shadow-black drop-shadow-md">{likeCount || ''}</span>
                </button>

                <button className="flex flex-col items-center gap-1 group">
                    <div className="w-10 h-10 bg-zinc-800/60 rounded-full flex items-center justify-center backdrop-blur-sm group-hover:bg-zinc-700/60 transition-colors">
                        <MessageCircle className="w-6 h-6 text-white" />
                    </div>
                    <span className="text-xs text-white font-medium shadow-black drop-shadow-md">{item.commentCount || ''}</span>
                </button>

                <button className="flex flex-col items-center gap-1 group" onClick={handleFavorite}>
                    <div className={`w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-sm transition-colors ${isFavorite ? 'bg-yellow-500/80' : 'bg-zinc-800/60 group-hover:bg-zinc-700/60'}`}>
                        <Star className={`w-6 h-6 ${isFavorite ? 'text-white fill-white' : 'text-white'}`} />
                    </div>
                    <span className="text-xs text-white font-medium shadow-black drop-shadow-md">
                        {isFavorite ? '已收藏' : '收藏'}
                    </span>
                </button>

                <button className="flex flex-col items-center gap-1 group">
                    <div className="w-10 h-10 bg-zinc-800/60 rounded-full flex items-center justify-center backdrop-blur-sm group-hover:bg-zinc-700/60 transition-colors">
                        <Share2 className="w-6 h-6 text-white" />
                    </div>
                    <span className="text-xs text-white font-medium shadow-black drop-shadow-md">{item.shareCount || ''}</span>
                </button>

                <button onClick={toggleMute} className="flex flex-col items-center gap-1 group">
                    <div className="w-10 h-10 bg-zinc-800/60 rounded-full flex items-center justify-center backdrop-blur-sm group-hover:bg-zinc-700/60 transition-colors">
                        {isMuted ? <VolumeX className="w-6 h-6 text-white" /> : <Volume2 className="w-6 h-6 text-white" />}
                    </div>
                    <span className="text-xs text-white font-medium shadow-black drop-shadow-md">
                        {isMuted ? '静音' : '有声'}
                    </span>
                </button>
            </div>
        </div>
    );
}