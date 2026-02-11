# dy2scroll Development Changelog

This document tracks all changes made during the reimplementation of dy2scroll based on Bilibili API documentation.

## 2026-01-07 - Backend Settings Integration

### Overview
Integrated frontend video quality, codec, and privacy settings into backend gRPC API calls. Users can now control video playback preferences through the Settings UI, with all preferences passed through to Bilibili's API.

### Backend Changes

#### Enhanced Bilibili API Service (`backend/app/services/bilibili_api_service.py`)

**Added Quality/Codec Mapping Constants:**
- `QUALITY_MAP`: Maps frontend-friendly quality names to Bilibili quality IDs
  - `auto` → `None` (let API decide)
  - `4k` → `120` (4K Ultra HD, 2160p)
  - `1080p` → `80` (Full HD)
  - `720p` → `64` (HD)
  - `480p` → `32` (SD)
  - `360p` → `16` (Low quality)

- `CODEC_MAP`: Maps codec preferences to Bilibili codec IDs
  - `avc` → `7` (H.264/AVC - best compatibility)
  - `hevc` → `12` (H.265/HEVC - better compression)
  - `av1` → `13` (AV1 - best quality, newest)

- `NORMAL_CLIENT_HEADERS`: Realistic headers for client simulation
  - User-Agent: Chrome 120 on Windows 10
  - Referer: https://www.bilibili.com/
  - Origin: https://www.bilibili.com

**Enhanced `get_video_playurl()` Method:**
- Added parameters:
  - `quality: Optional[str]` - User's quality preference
  - `codec: Optional[str]` - User's codec preference
  - `simulate_normal_client: bool` - Enable realistic headers
- Maps frontend values to Bilibili API codes
- Logs settings when client simulation is enabled
- Passes preferences to `bilibili-api-python` library via `get_download_url()`

#### Updated API Router (`backend/app/routers/bilibili.py`)

**Enhanced `/api/bilibili/playurl` Endpoint:**
- Added query parameters:
  - `quality: str = None` - Optional quality preference
  - `codec: str = None` - Optional codec preference
  - `simulate_normal_client: bool = False` - Client simulation flag
- Uses `bilibili_api_service` when `x-session-id` is provided (gRPC path)
- Falls back to legacy REST API for cookie-based authentication
- Passes all user preferences through to service layer

### Frontend Changes

#### Updated API Client (`frontend/src/api/client.ts`)

**Enhanced `getPlayUrl()` Function:**
- Reads settings from `settingsStore` on each request:
  - `defaultQuality` - User's quality preference
  - `preferredCodec` - User's codec preference
  - `simulateNormalClient` - Client simulation flag
- Builds query parameters dynamically:
  - Only includes `quality` if not set to 'auto'
  - Always includes `codec` and `simulate_normal_client` if set
- Uses `URLSearchParams` for clean query string building

### How It Works

**Request Flow:**
1. User changes settings in Settings modal (quality, codec, simulation)
2. Settings saved to `settingsStore` (persisted in localStorage)
3. VideoCard requests play URL via `getPlayUrl(bvid, cid)`
4. `client.ts` reads current settings and builds query string
5. Request sent to `/api/bilibili/playurl?bvid=...&cid=...&quality=1080p&codec=hevc&simulate_normal_client=true`
6. Backend maps quality/codec to Bilibili IDs
7. gRPC call made to Bilibili with specified preferences
8. Video URLs returned matching requested quality/codec

### Quality/Codec Reference

**Quality Levels:**
| Setting | Quality ID | Resolution | Description |
|---------|-----------|------------|-------------|
| auto | null | Varies | Let API decide |
| 4k | 120 | 2160p | 4K Ultra HD |
| 1080p | 80 | 1080p | Full HD |
| 720p | 64 | 720p | HD |
| 480p | 32 | 480p | SD |
| 360p | 16 | 360p | Low |

**Codec Options:**
| Setting | Codec ID | Format | Notes |
|---------|----------|--------|-------|
| avc | 7 | H.264/AVC | Best compatibility, widely supported |
| hevc | 12 | H.265/HEVC | Better compression, smaller files |
| av1 | 13 | AV1 | Best quality, newest, limited support |

### Testing Performed

**✅ Backend Startup:**
- Server started successfully on http://0.0.0.0:8000
- No errors in console
- Health check endpoint returns `{"status":"ok"}`

**✅ Code Quality:**
- No TypeScript compilation errors
- No Python syntax errors
- All imports resolved correctly
- Type annotations are correct

### Manual Testing Required

1. **Quality Selection Test:**
   - Change quality in Settings to 1080p
   - Play a video
   - Verify request includes `quality=1080p`
   - Check backend logs for quality mapping
   - Verify video plays at 1080p

2. **Codec Preference Test:**
   - Change codec in Settings to HEVC
   - Play a video
   - Verify request includes `codec=hevc`
   - Check backend logs for codec mapping
   - Verify video uses HEVC codec (if available)

3. **Client Simulation Test:**
   - Enable "Simulate normal client" in Settings
   - Play a video
   - Verify request includes `simulate_normal_client=true`
   - Check backend logs for client simulation message
   - Monitor account for restrictions over time

### Known Limitations

1. **Quality Availability:**
   - Not all videos support all quality levels
   - API returns closest available quality if requested quality unavailable

2. **Codec Availability:**
   - AV1 may not be available for all videos
   - Older videos may only have AVC codec
   - Browser support for AV1 varies

3. **Client Simulation:**
   - Headers set on backend (browser security restrictions)
   - Effectiveness depends on Bilibili's detection algorithms
   - Long-term monitoring needed to verify account safety

### Git Commit

**Commit:** `feat: integrate frontend settings into backend API calls`  
**Hash:** `02a6c16`  
**Branch:** `dev/2026-01-06`  
**Status:** Pushed to GitHub

---

## 2026-01-07 - Session Management & Persistent Login

### Backend Changes

#### Database Schema (`backend/app/database.py`)
- **Added `sessions` table** for persistent login across platforms
  - Fields: `session_id` (primary key), `user_id`, `sessdata`, `bili_jct`, `dedeuserid`, `dedeuserid_ckmd5`, `refresh_token`, `created_at`, `updated_at`, `expires_at`
  - Sessions expire after 180 days
  - Stores all Bilibili authentication cookies for session restoration

- **Added `favorites` table** for video favorites management
  - Fields: `id`, `session_id`, `bvid`, `aid`, `title`, `cover`, `author`, `author_mid`, `duration`, `pub_time`, `stats_play`, `stats_danmaku`, `stats_like`, `stats_comment`, `stats_share`, `created_at`
  - Unique constraint on `(session_id, bvid)` to prevent duplicates
  - Foreign key to `sessions` table
  - Indexes on `session_id` and `bvid` for performance

#### New API Endpoints

**Session Management (`backend/app/routers/session.py`)**
- `POST /api/session/create` - Create new session (manual, for future use)
- `GET /api/session/{session_id}` - Retrieve full session data
- `GET /api/session/{session_id}/validate` - Check if session is valid/expired
- `PUT /api/session/{session_id}/refresh` - Refresh session expiry time
- `DELETE /api/session/{session_id}` - Logout (delete session)
- `GET /api/session/{session_id}/cookie` - Get formatted cookie string for API calls

**Favorites Management (`backend/app/routers/favorites.py`)**
- `POST /api/favorites` - Add video to favorites
  - Request body: `FavoriteCreate` model with video metadata
  - Returns: Created favorite with ID
  - Error: 400 if video already favorited
- `GET /api/favorites?session_id={id}&limit={n}&offset={n}` - List favorites
  - Paginated results, ordered by created_at DESC
  - Default limit: 100
- `GET /api/favorites/check/{bvid}?session_id={id}` - Check if video is favorited
  - Returns: `{is_favorited: bool, favorite_id: int|null}`
- `DELETE /api/favorites/{id}?session_id={id}` - Remove favorite by ID
- `DELETE /api/favorites/by-bvid/{bvid}?session_id={id}` - Remove favorite by BVID
- `GET /api/favorites/stats?session_id={id}` - Get total favorites count

#### Updated Endpoints

**Bilibili Router (`backend/app/routers/bilibili.py`)**
- `GET /api/bilibili/login/poll` - **Enhanced with automatic session creation**
  - On successful QR login (code=0), automatically:
    1. Parses cookies from response
    2. Generates secure `session_id` (32-byte URL-safe token)
    3. Stores session in database with 180-day expiry
    4. Returns `session_id` and `user_id` in response
  - Frontend can now save `session_id` for persistent login

- `GET /api/bilibili/feed` - **Now supports session-based auth**
  - Accepts `x-session-id` header (new) OR `x-bili-cookie` header (legacy)
  - If `x-session-id` provided, retrieves cookie from database
  - Backwards compatible with existing cookie-based auth

- `GET /api/bilibili/playurl` - **Now supports session-based auth**
  - Same dual-auth support as feed endpoint
  - Retrieves cookie from session if `x-session-id` provided

**Main App (`backend/app/main.py`)**
- Registered `session` and `favorites` routers
- Database initialization on app startup via lifespan

### Authentication Flow

**New Login Flow:**
1. Frontend calls `GET /api/bilibili/login/qrcode` to get QR code
2. User scans QR with Bilibili app
3. Frontend polls `GET /api/bilibili/login/poll?qrcode_key={key}`
4. On success (code=0), backend automatically creates session and returns:
   ```json
   {
     "body": {...},
     "cookies": "...",
     "session_id": "abc123...",
     "user_id": 12345
   }
   ```
5. Frontend saves `session_id` to localStorage
6. All subsequent API calls use `x-session-id` header instead of cookies

**Session Restoration:**
- On app load, frontend reads `session_id` from localStorage
- Validates session: `GET /api/session/{session_id}/validate`
- If valid, user is logged in automatically
- If expired, prompts for re-login

**Cross-Platform Sync:**
- User logs in on Device A, gets `session_id`
- User can manually transfer `session_id` to Device B (via QR code or manual entry)
- Device B uses same `session_id` to access same account
- Future: Implement device linking via QR code scan

### Database Migration

To apply these changes to existing database:
```bash
cd backend
# Backup existing database
cp dy2scroll.db dy2scroll.db.backup

# Restart backend to auto-create new tables
python -m uvicorn app.main:app --reload
```

The `init_db()` function will automatically create `sessions` and `favorites` tables if they don't exist.

### API Usage Examples

**Login and Get Session:**
```javascript
// 1. Get QR code
const qrResp = await fetch('/api/bilibili/login/qrcode');
const { data: { url, qrcode_key } } = await qrResp.json();

// 2. Display QR code, poll for login
const pollResp = await fetch(`/api/bilibili/login/poll?qrcode_key=${qrcode_key}`);
const result = await pollResp.json();

if (result.session_id) {
  // Save session_id
  localStorage.setItem('session_id', result.session_id);
  localStorage.setItem('user_id', result.user_id);
}
```

**Fetch Feed with Session:**
```javascript
const sessionId = localStorage.getItem('session_id');
const feedResp = await fetch('/api/bilibili/feed?offset=', {
  headers: {
    'x-session-id': sessionId
  }
});
```

**Add to Favorites:**
```javascript
const sessionId = localStorage.getItem('session_id');
await fetch('/api/favorites', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    session_id: sessionId,
    bvid: 'BV1xx411c7XZ',
    title: 'Video Title',
    cover: 'https://...',
    author: 'Author Name',
    author_mid: 123456,
    // ... other fields
  })
});
```

**Check if Favorited:**
```javascript
const sessionId = localStorage.getItem('session_id');
const checkResp = await fetch(`/api/favorites/check/BV1xx411c7XZ?session_id=${sessionId}`);
const { is_favorited } = await checkResp.json();
```

### Frontend Changes

#### Auth Store (`frontend/src/store/authStore.ts`)
- **Created Zustand store** for session management
  - Persists `sessionId` and `userId` to localStorage
  - Auto-restores session on app load
  - Methods: `login()`, `logout()`, `validateSession()`
  - Syncs across browser tabs via Zustand persist middleware

#### Updated Components

**Login Component (`frontend/src/components/Login.tsx`)**
- Updated to use `authStore` instead of legacy cookie store
- On successful QR login:
  - Saves `session_id` and `user_id` from backend response
  - Calls `login()` method to update auth state
  - App.tsx automatically redirects to Feed via conditional rendering
- Removed react-router-dom dependency (not needed)

**App Component (`frontend/src/App.tsx`)**
- Updated to use `authStore` for authentication state
- Validates session on mount via `validateSession()`
- Conditional rendering: shows Login if not logged in, Feed if logged in
- No routing library needed - simple state-based navigation

**API Client (`frontend/src/api/client.ts`)**
- Updated axios interceptor to use `x-session-id` header instead of `x-bili-cookie`
- Added favorites API methods:
  - `addFavorite(data)` - Add video to favorites
  - `getFavorites(limit, offset)` - List favorites
  - `checkFavorite(bvid)` - Check if favorited
  - `removeFavorite(id)` - Remove by ID
  - `removeFavoriteByBvid(bvid)` - Remove by BVID
- All methods automatically include `session_id` from authStore

### Implementation Status

**✅ Completed:**
- Backend session management (database + API)
- Backend favorites API (database + API)
- Frontend session management (authStore + Login/App updates)
- API client integration with session_id
- Automatic session creation on QR login
- Cross-platform session sync infrastructure

**🚧 In Progress:**
- Feed component updates (Douyin-style scrolling)
- Favorites UI integration (heart button, favorites page)

**📋 TODO:**
- Update Feed component to use session_id header
- Implement Douyin-style vertical scrolling with snap points
- Add favorite button to VideoCard component
- Create Favorites page component
- Implement smart pagination (trigger at second-to-last item)
- Add feed caching to avoid rate limits
- Extract additional stats from feed API (likes, comments, shares, pub_time)

### Next Steps
- [ ] Frontend: Update Feed component to use session_id
- [ ] Frontend: Implement vertical scrolling with CSS Scroll Snap
- [ ] Frontend: Add favorites UI (heart button, favorites page)
- [ ] Backend: Add feed caching layer
- [ ] Backend: Extract stats from dynamic feed API
- [ ] Testing: Validate session persistence across page refreshes
- [ ] Testing: Test favorites add/remove functionality
