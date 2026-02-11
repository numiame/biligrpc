import { useEffect, useState, useCallback, useRef } from 'react';
import { useInView } from 'react-intersection-observer';
import { getFeed, getFavorites, getHistory } from '../api/client';
import { VideoCard } from './VideoCard';
import { VideoItem, useStore } from '../store/useStore';
import { LogOut } from 'lucide-react';
import { Settings } from './Settings';
import { useAuthStore } from '../store/authStore';

export function Feed() {
    const [items, setItems] = useState<VideoItem[]>([]);
    const [offset, setOffset] = useState('');
    const [loading, setLoading] = useState(false);
    const [hasMore, setHasMore] = useState(true);
    const { mode, setMode } = useStore();
    const { logout } = useAuthStore();
    const scrollContainerRef = useRef<HTMLDivElement>(null);

    const { ref, inView } = useInView({ threshold: 0 });

    const mapFeedItem = (item: any): VideoItem => {
        if (!item.bvid && !item.aid) return null as any;

        return {
            dyn_id: item.dyn_id || '',
            bvid: item.bvid || '',
            aid: item.aid || 0,
            cid: item.cid || 0,
            title: item.title || '',
            cover: item.cover || '',
            author: item.author || '',
            avatar: item.avatar || '',
            duration: item.duration || '',
            playCount: item.play_count || '',
            danmaku: item.danmaku_count || '',
            likeCount: item.like_count || 0,
            commentCount: item.comment_count || 0,
            shareCount: item.share_count || 0,
            pubTime: item.pub_time || '',
            isLiked: item.is_liked || false,
        };
    };

    const mapFavoriteItem = (item: any): VideoItem => ({
        bvid: item.bvid,
        aid: item.aid || 0,
        cid: item.cid || 0,
        title: item.title,
        cover: item.cover,
        author: item.author,
        avatar: item.avatar || 'https://i0.hdslb.com/bfs/face/member/noface.jpg',
        desc: '收藏',
    });

    const mapHistoryItem = (item: any): VideoItem => ({
        bvid: item.bvid,
        title: item.title,
        cover: item.cover,
        author: item.author,
        avatar: item.avatar || 'https://i0.hdslb.com/bfs/face/member/noface.jpg',
        desc: '最近观看',
    });

    const loadMore = useCallback(async (isInitial = false) => {
        if (loading) return;
        if (!isInitial && !hasMore && mode === 'dynamic') return;
        setLoading(true);
        try {
            if (mode === 'dynamic') {
                const res = await getFeed(isInitial ? '' : offset);
                if (res.items) {
                    const newItems = res.items
                        .map(mapFeedItem)
                        .filter((i: any) => i !== null);

                    setItems(prev => isInitial ? newItems : [...prev, ...newItems]);
                    setOffset(res.offset || '');
                    setHasMore(res.has_more ?? false);
                }
            } else if (mode === 'favorites') {
                if (isInitial) {
                    const res = await getFavorites();
                    if (Array.isArray(res)) {
                        setItems(res.map(mapFavoriteItem));
                    }
                }
            } else if (mode === 'history') {
                if (isInitial) {
                    const res = await getHistory();
                    if (Array.isArray(res)) {
                        setItems(res.map(mapHistoryItem));
                    }
                }
            }
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    }, [offset, loading, mode, hasMore]);

    useEffect(() => {
        setItems([]);
        setOffset('');
        setHasMore(true);
        loadMore(true);
    }, [mode]);

    useEffect(() => {
        if (mode === 'dynamic' && items.length > 0 && scrollContainerRef.current) {
            scrollContainerRef.current.scrollTo({ top: 0, behavior: 'smooth' });
        }
    }, [mode, items.length]);

    useEffect(() => {
        if (inView && mode === 'dynamic' && hasMore) {
            loadMore();
        }
    }, [inView, mode, hasMore]);

    return (
        <div className="h-full w-full relative bg-black">
            {/* Top Bar */}
            <div className="absolute top-0 left-0 right-0 z-50 p-4 flex justify-between items-center pointer-events-none">
                <div className="flex items-center gap-4 pointer-events-auto">
                    <div className="flex bg-black/40 backdrop-blur-md rounded-full p-1 border border-white/10 overflow-x-auto max-w-[200px] sm:max-w-none no-scrollbar">
                        <button
                            onClick={() => setMode('dynamic')}
                            className={`px-4 py-1 rounded-full text-sm font-bold transition-colors whitespace-nowrap ${mode === 'dynamic' ? 'bg-white text-black' : 'text-zinc-400 hover:text-white'}`}
                        >
                            关注
                        </button>
                        <button
                            onClick={() => setMode('favorites')}
                            className={`px-4 py-1 rounded-full text-sm font-bold transition-colors whitespace-nowrap ${mode === 'favorites' ? 'bg-white text-black' : 'text-zinc-400 hover:text-white'}`}
                        >
                            收藏
                        </button>
                        <button
                            onClick={() => setMode('history')}
                            className={`px-4 py-1 rounded-full text-sm font-bold transition-colors whitespace-nowrap ${mode === 'history' ? 'bg-white text-black' : 'text-zinc-400 hover:text-white'}`}
                        >
                            历史
                        </button>
                    </div>
                </div>
                <div className="flex gap-2">
                    <Settings />
                    <button
                        onClick={() => {
                            if (confirm("确定退出登录？")) logout();
                        }}
                        className="pointer-events-auto bg-black/20 backdrop-blur-md p-2 rounded-full text-white hover:bg-white/20 transition-colors border border-white/10"
                    >
                        <LogOut size={20} />
                    </button>
                </div>
            </div>

            <div
                ref={scrollContainerRef}
                className="h-full w-full overflow-y-scroll snap-y snap-mandatory scroll-smooth bg-black no-scrollbar"
            >
                {items.map((item, index) => {
                    const isSecondLast = index === items.length - 2;
                    return (
                        <div
                            key={`${item.bvid || item.dyn_id}-${index}`}
                            className="h-full w-full snap-start relative"
                            ref={isSecondLast ? ref : undefined}
                        >
                            <VideoCard item={item} />
                        </div>
                    );
                })}

                {/* Loading Indicator */}
                {mode === 'dynamic' && hasMore && (
                    <div className="h-20 w-full snap-start flex items-center justify-center text-zinc-500">
                        {loading && "加载中..."}
                    </div>
                )}

                {/* Empty State */}
                {!loading && items.length === 0 && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-zinc-500 z-10 pointer-events-none">
                        <p className="text-xl font-bold">暂无视频</p>
                        <p className="text-sm mt-2">模式: {mode === 'dynamic' ? '关注' : mode === 'favorites' ? '收藏' : '历史'}</p>
                        <button
                            onClick={() => loadMore(true)}
                            className="mt-4 px-4 py-2 bg-zinc-800 rounded-full text-white pointer-events-auto hover:bg-zinc-700"
                        >
                            重试
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}