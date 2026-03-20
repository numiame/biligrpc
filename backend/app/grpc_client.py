"""
gRPC client for Bilibili APIs.
Handles channel management, metadata generation, and authentication.
"""
import hashlib
import os
import random
import string
import sys
import time
from pathlib import Path

import grpc

# Add proto output dir to sys.path so generated imports work
_proto_dir = str(Path(__file__).resolve().parent / "proto")
if _proto_dir not in sys.path:
    sys.path.insert(0, _proto_dir)

# These imports will work after proto compilation
try:
    from bilibili.metadata import metadata_pb2
    from bilibili.metadata.device import device_pb2
    from bilibili.metadata.network import network_pb2
    from bilibili.metadata.locale import locale_pb2
    from bilibili.metadata.fawkes import fawkes_pb2
    from bilibili.metadata.restriction import restriction_pb2
    from bilibili.metadata.parabox import parabox_pb2
    from bilibili.app.dynamic.v2 import dynamic_pb2, dynamic_pb2_grpc
    from bilibili.app.playurl.v1 import playurl_pb2, playurl_pb2_grpc
    PROTO_AVAILABLE = True
except ImportError as e:
    PROTO_AVAILABLE = False
    print(f"[WARN] Proto stubs not found. Run compile_proto.py first. Error: {e}")


# ─── Constants ───────────────────────────────────────────────────────────
GRPC_HOST = "app.bilibili.com:443"
APP_KEY = "1d8b6e7d45233436"
MOBI_APP = "android"
PLATFORM = "android"
CHANNEL = "master"
BUILD = 7380300
APP_ID = 1
VERSION = "7.38.0"
USER_AGENT = f"Bilibili Freedoooooom/MarkII libgrpc-java-cronet/1.36.1"


def _generate_buvid() -> str:
    """Generate a plausible buvid string."""
    mac = "".join(random.choices("0123456789ABCDEF", k=12))
    mac = ":".join(mac[i:i+2] for i in range(0, 12, 2))
    md5 = hashlib.md5(mac.encode()).hexdigest()
    return f"XY{md5[2]}{md5[12]}{md5[22]}{md5}"


def _generate_trace_id() -> str:
    """Generate x-bili-trace-id."""
    rand_hex = "".join(random.choices("0123456789abcdef", k=32))
    b_arr = list(rand_hex)
    ts_hex = hex(int(time.time()))[2:]
    b_arr[2] = "4"
    idx = 12
    for c in ts_hex:
        b_arr[idx] = c
        idx += 1
        if idx >= 20:
            break
    return "".join(b_arr[:32]) + "".join(b_arr[:16]) + "01"


def _generate_aurora_eid(mid: int) -> str:
    """Generate x-bili-aurora-eid from user mid."""
    if mid <= 0:
        return ""
    import base64
    mid_bytes = str(mid).encode()
    # Simple XOR encoding
    result = bytearray(len(mid_bytes))
    table = b"ad1va46a7lza"
    for i, b in enumerate(mid_bytes):
        result[i] = b ^ table[i % len(table)]
    return base64.b64encode(result).decode()


class BiliGRPCClient:
    """Singleton-ish gRPC client for Bilibili."""

    def __init__(self):
        self._channel = None
        self._buvid = _generate_buvid()

    @property
    def channel(self) -> grpc.Channel:
        if self._channel is None:
            creds = grpc.ssl_channel_credentials()
            options = [
                ("grpc.keepalive_time_ms", 10000),
            ]
            self._channel = grpc.secure_channel(GRPC_HOST, creds, options=options)
        return self._channel

    def build_metadata(self, access_key: str = "", mid: int = 0, cookie: str = "") -> list:
        """Build the full gRPC metadata headers."""
        if not PROTO_AVAILABLE:
            raise RuntimeError("Proto stubs not compiled. Run compile_proto.py first.")

        md = []

        # ── ASCII metadata ────────────────────────────
        md.append(("user-agent", USER_AGENT))
        md.append(("x-bili-aurora-zone", "sh001"))

        if mid > 0:
            md.append(("x-bili-mid", str(mid)))
            eid = _generate_aurora_eid(mid)
            if eid:
                md.append(("x-bili-aurora-eid", eid))

        md.append(("x-bili-trace-id", _generate_trace_id()))

        if access_key:
            md.append(("authorization", f"identify_v1 {access_key}"))

        if cookie:
            md.append(("cookie", cookie))

        md.append(("buvid", self._buvid))

        # ── Binary metadata (proto-serialized) ────────
        # x-bili-metadata-bin
        meta_msg = metadata_pb2.Metadata(
            access_key=access_key,
            mobi_app=MOBI_APP,
            build=BUILD,
            channel=CHANNEL,
            buvid=self._buvid,
            platform=PLATFORM,
        )
        md.append(("x-bili-metadata-bin", meta_msg.SerializeToString()))

        # x-bili-device-bin
        device_msg = device_pb2.Device(
            app_id=APP_ID,
            build=BUILD,
            buvid=self._buvid,
            mobi_app=MOBI_APP,
            platform=PLATFORM,
            channel=CHANNEL,
            brand="google",
            model="Pixel 7",
            osver="14",
            version_name=VERSION,
        )
        md.append(("x-bili-device-bin", device_msg.SerializeToString()))

        # x-bili-network-bin
        network_msg = network_pb2.Network(
            type=network_pb2.WIFI,
        )
        md.append(("x-bili-network-bin", network_msg.SerializeToString()))

        # x-bili-locale-bin
        locale_msg = locale_pb2.Locale(
            c_locale=locale_pb2.LocaleIds(language="zh", region="CN"),
            s_locale=locale_pb2.LocaleIds(language="zh", region="CN"),
            timezone="Asia/Shanghai",
        )
        md.append(("x-bili-locale-bin", locale_msg.SerializeToString()))

        # x-bili-fawkes-req-bin
        fawkes_msg = fawkes_pb2.FawkesReq(
            appkey=APP_KEY,
            env="prod",
        )
        md.append(("x-bili-fawkes-req-bin", fawkes_msg.SerializeToString()))

        # x-bili-restriction-bin
        restriction_msg = restriction_pb2.Restriction()
        md.append(("x-bili-restriction-bin", restriction_msg.SerializeToString()))

        # x-bili-exps-bin
        exps_msg = parabox_pb2.Exps()
        md.append(("x-bili-exps-bin", exps_msg.SerializeToString()))

        return md

    # ─── Dynamic Feed ───────────────────────────────────────────────
    def dyn_video(self, access_key: str = "", mid: int = 0, offset: str = "", page: int = 1, cookie: str = ""):
        """Fetch video dynamic feed via DynVideo RPC."""
        stub = dynamic_pb2_grpc.DynamicStub(self.channel)
        metadata = self.build_metadata(access_key, mid, cookie=cookie)
        req = dynamic_pb2.DynVideoReq(
            update_baseline=offset,
            page=page,
            refresh_type=dynamic_pb2.Refresh.Value("refresh_history") if offset else dynamic_pb2.Refresh.Value("refresh_new"),
            local_time=8,
        )
        try:
            resp = stub.DynVideo(req, metadata=metadata, timeout=10)
            return self._parse_dyn_video_reply(resp)
        except grpc.RpcError as e:
            return {"error": str(e), "code": e.code().name if hasattr(e.code(), "name") else str(e)}

    def dyn_all(self, access_key: str = "", mid: int = 0, offset: str = "", page: int = 1, cookie: str = ""):
        """Fetch all dynamic feed via DynAll RPC."""
        stub = dynamic_pb2_grpc.DynamicStub(self.channel)
        metadata = self.build_metadata(access_key, mid, cookie=cookie)
        req = dynamic_pb2.DynAllReq(
            offset=offset,
            page=page,
            refresh_type=dynamic_pb2.Refresh.Value("refresh_history") if offset else dynamic_pb2.Refresh.Value("refresh_new"),
            local_time=8,
        )
        try:
            resp = stub.DynAll(req, metadata=metadata, timeout=10)
            return self._parse_dyn_all_reply(resp)
        except grpc.RpcError as e:
            return {"error": str(e), "code": e.code().name if hasattr(e.code(), "name") else str(e)}

    def _parse_dyn_video_reply(self, resp) -> dict:
        """Parse DynVideoReply into JSON-friendly dict."""
        items = []
        dyn_list = resp.dynamic_list if resp.HasField("dynamic_list") else None
        if dyn_list:
            for dyn_item in dyn_list.list:
                parsed = self._parse_dynamic_item(dyn_item)
                if parsed:
                    items.append(parsed)
            return {
                "items": items,
                "offset": dyn_list.history_offset if hasattr(dyn_list, "history_offset") else "",
                "has_more": dyn_list.has_more if hasattr(dyn_list, "has_more") else False,
                "update_baseline": dyn_list.update_baseline if hasattr(dyn_list, "update_baseline") else "",
            }
        return {"items": [], "offset": "", "has_more": False}

    def _parse_dyn_all_reply(self, resp) -> dict:
        """Parse DynAllReply into JSON-friendly dict."""
        items = []
        dyn_list = resp.dynamic_list if resp.HasField("dynamic_list") else None
        if dyn_list:
            for dyn_item in dyn_list.list:
                parsed = self._parse_dynamic_item(dyn_item)
                if parsed:
                    items.append(parsed)
            return {
                "items": items,
                "offset": dyn_list.history_offset if hasattr(dyn_list, "history_offset") else "",
                "has_more": dyn_list.has_more if hasattr(dyn_list, "has_more") else False,
            }
        return {"items": [], "offset": "", "has_more": False}

    def _parse_dynamic_item(self, dyn_item) -> dict | None:
        """Parse a single DynamicItem into a flat dict."""
        result = {
            "dyn_id": "",
            "dyn_type": "",
            "bvid": "",
            "aid": 0,
            "cid": 0,
            "title": "",
            "cover": "",
            "duration": "",
            "author": "",
            "author_mid": 0,
            "avatar": "",
            "pub_time": "",
            "pub_ts": 0,
            "play_count": "",
            "danmaku_count": "",
            "like_count": 0,
            "comment_count": 0,
            "share_count": 0,
            "is_liked": False,
        }

        for module in dyn_item.modules:
            # ModuleAuthor (type=1)
            if module.HasField("module_author"):
                author = module.module_author
                result["author"] = author.author.name if author.HasField("author") else ""
                result["avatar"] = author.author.face if author.HasField("author") else ""
                result["author_mid"] = author.author.mid if author.HasField("author") else 0
                result["pub_time"] = author.ptime_label_text if hasattr(author, "ptime_label_text") else ""
                if hasattr(author, "pub_ts"):
                    result["pub_ts"] = author.pub_ts

            # ModuleDynamic (type=2)
            if module.HasField("module_dynamic"):
                dyn_module = module.module_dynamic
                if dyn_module.HasField("dyn_archive"):
                    archive = dyn_module.dyn_archive
                    result["bvid"] = archive.bvid if hasattr(archive, "bvid") else ""
                    result["aid"] = archive.avid if hasattr(archive, "avid") else 0
                    result["cid"] = archive.cid if hasattr(archive, "cid") else 0
                    result["title"] = archive.title if hasattr(archive, "title") else ""
                    result["cover"] = archive.cover if hasattr(archive, "cover") else ""
                    result["duration"] = archive.cover_left_text_1 if hasattr(archive, "cover_left_text_1") else ""
                    # play/danmaku stats from archive
                    if hasattr(archive, "cover_left_text_2"):
                        result["play_count"] = archive.cover_left_text_2
                    if hasattr(archive, "cover_left_text_3"):
                        result["danmaku_count"] = archive.cover_left_text_3

            # ModuleStat (type=4)
            if module.HasField("module_stat"):
                stat = module.module_stat
                if hasattr(stat, "like"):
                    result["like_count"] = stat.like.count if hasattr(stat.like, "count") else 0
                    result["is_liked"] = stat.like.like_animation if hasattr(stat.like, "like_animation") else False
                if hasattr(stat, "reply"):
                    result["comment_count"] = stat.reply.count if hasattr(stat.reply, "count") else 0
                if hasattr(stat, "repost"):
                    result["share_count"] = stat.repost.count if hasattr(stat.repost, "count") else 0

        # Get dyn_id from extend
        if dyn_item.HasField("extend"):
            result["dyn_id"] = dyn_item.extend.dyn_id_str if hasattr(dyn_item.extend, "dyn_id_str") else ""
            result["dyn_type"] = str(dyn_item.card_type) if hasattr(dyn_item, "card_type") else ""

        # Filter: only return video dynamics
        if not result["bvid"] and not result["aid"]:
            return None

        return result

    # ─── Like/Unlike ────────────────────────────────────────────────
    def dyn_thumb(self, access_key: str, mid: int,
                  dyn_id: str, up: bool = True) -> dict:
        """Like or unlike a dynamic post via DynThumb RPC."""
        stub = dynamic_pb2_grpc.DynamicStub(self.channel)
        req = dynamic_pb2.DynThumbReq(
            uid=mid,
            dyn_id=dyn_id,
            type=dynamic_pb2.ThumbType.Value("thumb") if up else dynamic_pb2.ThumbType.Value("cancel"),
        )
        metadata = self.build_metadata(access_key, mid)
        try:
            stub.DynThumb(req, metadata=metadata, timeout=10)
            return {"success": True}
        except grpc.RpcError as e:
            return {"error": str(e), "code": e.code().name if hasattr(e.code(), "name") else str(e)}

    # ─── Play URL ───────────────────────────────────────────────────
    def play_view(self, access_key: str, mid: int,
                  aid: int, cid: int,
                  qn: int = 116, fnval: int = 4048,
                  prefer_codec: int = 2) -> dict:
        """Get video play URL via PlayView RPC."""
        stub = playurl_pb2_grpc.PlayURLStub(self.channel)
        req = playurl_pb2.PlayViewReq(
            aid=aid,
            cid=cid,
            qn=qn,
            fnver=0,
            fnval=fnval,
            force_host=2,
            fourk=True,
            prefer_codec_type=prefer_codec,
        )
        metadata = self.build_metadata(access_key, mid)
        try:
            resp = stub.PlayView(req, metadata=metadata, timeout=10)
            return self._parse_play_view_reply(resp)
        except grpc.RpcError as e:
            return {"error": str(e), "code": e.code().name if hasattr(e.code(), "name") else str(e)}

    def _parse_play_view_reply(self, resp) -> dict:
        """Parse PlayViewReply into JSON-friendly dict."""
        vi = resp.video_info if resp.HasField("video_info") else None
        if not vi:
            return {"error": "No video info in response"}

        result = {
            "quality": vi.quality,
            "format": vi.format,
            "timelength": vi.timelength,
            "video_codecid": vi.video_codecid,
            "streams": [],
            "dash_audio": [],
        }

        # Parse stream list (video streams)
        for stream in vi.stream_list:
            si = stream.stream_info
            stream_data = {
                "quality": si.quality,
                "format": si.format,
                "description": si.description,
                "display_desc": si.display_desc if hasattr(si, "display_desc") else "",
                "need_vip": si.need_vip,
                "need_login": si.need_login,
            }
            if stream.HasField("dash_video"):
                dv = stream.dash_video
                stream_data["dash_video"] = {
                    "base_url": dv.base_url,
                    "backup_url": list(dv.backup_url),
                    "bandwidth": dv.bandwidth,
                    "codecid": dv.codecid,
                    "size": dv.size,
                    "width": dv.width,
                    "height": dv.height,
                    "frame_rate": dv.frame_rate,
                }
            result["streams"].append(stream_data)

        # Parse dash audio
        for audio in vi.dash_audio:
            result["dash_audio"].append({
                "id": audio.id,
                "base_url": audio.baseUrl,
                "backup_url": list(audio.backup_url),
                "bandwidth": audio.bandwidth,
                "codecid": audio.codecid,
                "size": audio.size,
            })

        return result


# Singleton instance
grpc_client = BiliGRPCClient()
