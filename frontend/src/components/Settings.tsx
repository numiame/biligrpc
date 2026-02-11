import { useState } from 'react';
import { X, Settings as SettingsIcon } from 'lucide-react';
import { useSettingsStore, VideoQuality, VideoCodec, PlaybackMode } from '../store/settingsStore';

export function Settings() {
    const [isOpen, setIsOpen] = useState(false);
    const {
        defaultQuality,
        preferredCodec,
        defaultMuted,
        playbackMode,
        setDefaultQuality,
        setPreferredCodec,
        setDefaultMuted,
        setPlaybackMode,
    } = useSettingsStore();

    const qualities: { value: VideoQuality; label: string }[] = [
        { value: 'auto', label: '自动 (推荐)' },
        { value: '4k', label: '4K (2160p)' },
        { value: '1080p', label: '全高清 (1080p)' },
        { value: '720p', label: '高清 (720p)' },
        { value: '480p', label: '标清 (480p)' },
        { value: '360p', label: '流畅 (360p)' },
    ];

    const codecs: { value: VideoCodec; label: string; description: string }[] = [
        { value: 'avc', label: 'H.264/AVC', description: '最佳兼容性' },
        { value: 'hevc', label: 'H.265/HEVC', description: '更好画质，更小体积' },
        { value: 'av1', label: 'AV1', description: '最佳画质，最新标准' },
    ];

    const playbackModes: { value: PlaybackMode; label: string; description: string }[] = [
        { value: 'loop', label: '循环播放', description: '重复播放当前视频' },
        { value: 'pause-on-end', label: '播完暂停', description: '视频结束后暂停' },
        { value: 'auto-next', label: '自动下一个', description: '自动播放下一个视频' },
    ];

    return (
        <>
            <button
                onClick={() => setIsOpen(true)}
                className="pointer-events-auto bg-black/20 backdrop-blur-md p-2 rounded-full text-white hover:bg-white/20 transition-colors border border-white/10"
                title="设置"
            >
                <SettingsIcon size={20} />
            </button>

            {isOpen && (
                <div
                    className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-sm pointer-events-auto"
                    onClick={() => setIsOpen(false)}
                >
                    <div
                        className="bg-zinc-900 rounded-2xl shadow-2xl max-w-md w-full mx-4 max-h-[80vh] overflow-y-auto border border-zinc-800"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="flex items-center justify-between p-6 border-b border-zinc-800">
                            <h2 className="text-xl font-bold text-white">设置</h2>
                            <button onClick={() => setIsOpen(false)} className="p-2 hover:bg-zinc-800 rounded-full transition-colors">
                                <X className="w-5 h-5 text-zinc-400" />
                            </button>
                        </div>

                        <div className="p-6 space-y-6">
                            {/* Video Quality */}
                            <div>
                                <label className="block text-sm font-medium text-white mb-3">默认画质</label>
                                <div className="space-y-2">
                                    {qualities.map((q) => (
                                        <label key={q.value} className="flex items-center p-3 rounded-lg hover:bg-zinc-800 cursor-pointer transition-colors">
                                            <input type="radio" name="quality" value={q.value} checked={defaultQuality === q.value} onChange={() => setDefaultQuality(q.value)} className="w-4 h-4 text-blue-500" />
                                            <span className="ml-3 text-sm text-zinc-200">{q.label}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            {/* Video Codec */}
                            <div>
                                <label className="block text-sm font-medium text-white mb-3">首选编码</label>
                                <div className="space-y-2">
                                    {codecs.map((c) => (
                                        <label key={c.value} className="flex items-start p-3 rounded-lg hover:bg-zinc-800 cursor-pointer transition-colors">
                                            <input type="radio" name="codec" value={c.value} checked={preferredCodec === c.value} onChange={() => setPreferredCodec(c.value)} className="w-4 h-4 mt-0.5 text-blue-500" />
                                            <div className="ml-3">
                                                <div className="text-sm text-zinc-200">{c.label}</div>
                                                <div className="text-xs text-zinc-500">{c.description}</div>
                                            </div>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            {/* Mute */}
                            <div>
                                <label className="block text-sm font-medium text-white mb-3">播放设置</label>
                                <label className="flex items-center justify-between p-3 rounded-lg hover:bg-zinc-800 cursor-pointer transition-colors">
                                    <span className="text-sm text-zinc-200">默认静音</span>
                                    <input type="checkbox" checked={defaultMuted} onChange={(e) => setDefaultMuted(e.target.checked)} className="w-4 h-4 text-blue-500 rounded" />
                                </label>
                            </div>

                            {/* Playback Mode */}
                            <div>
                                <label className="block text-sm font-medium text-white mb-3">播放模式</label>
                                <div className="space-y-2">
                                    {playbackModes.map((m) => (
                                        <label key={m.value} className="flex items-start p-3 rounded-lg hover:bg-zinc-800 cursor-pointer transition-colors">
                                            <input type="radio" name="playbackMode" value={m.value} checked={playbackMode === m.value} onChange={() => setPlaybackMode(m.value)} className="w-4 h-4 mt-0.5 text-blue-500" />
                                            <div className="ml-3">
                                                <div className="text-sm text-zinc-200">{m.label}</div>
                                                <div className="text-xs text-zinc-500">{m.description}</div>
                                            </div>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <div className="p-4 bg-blue-500/10 border border-blue-500/20 rounded-lg">
                                <p className="text-xs text-blue-300">
                                    💡 <strong>提示：</strong>本应用使用 gRPC API 直接与B站通信，所有请求自动模拟官方客户端行为。
                                </p>
                            </div>
                        </div>

                        <div className="p-6 border-t border-zinc-800">
                            <button onClick={() => setIsOpen(false)} className="w-full py-3 bg-blue-500 hover:bg-blue-600 text-white font-medium rounded-lg transition-colors">
                                保存并关闭
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
}
