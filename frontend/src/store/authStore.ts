import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { validateSession as apiValidateSession } from '../api/client';

interface AuthState {
    sessionId: string | null;
    userId: number | null;
    isLoggedIn: boolean;

    login: (sessionId: string, userId: number) => void;
    logout: () => void;
    validateSession: () => Promise<boolean>;
}

export const useAuthStore = create<AuthState>()(
    persist(
        (set, get) => ({
            sessionId: null,
            userId: null,
            isLoggedIn: false,

            login: (sessionId: string, userId: number) => {
                localStorage.setItem('dy2scroll-session-id', sessionId);
                set({ sessionId, userId, isLoggedIn: true });
            },

            logout: () => {
                localStorage.removeItem('dy2scroll-session-id');
                set({ sessionId: null, userId: null, isLoggedIn: false });
            },

            validateSession: async () => {
                const { sessionId } = get();
                if (!sessionId) {
                    set({ isLoggedIn: false });
                    return false;
                }

                try {
                    const data = await apiValidateSession(sessionId);
                    if (data.valid) {
                        localStorage.setItem('dy2scroll-session-id', sessionId);
                        set({ isLoggedIn: true, userId: data.user_id });
                        return true;
                    } else {
                        set({ isLoggedIn: false });
                        return false;
                    }
                } catch {
                    set({ isLoggedIn: false });
                    return false;
                }
            },
        }),
        {
            name: 'dy2scroll-auth',
        }
    )
);
