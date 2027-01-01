import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/apiClient';
import { isSupabaseConfigured, supabase } from '../services/supabaseClient';
import { silentSyncPushSubscription } from '../utils/pushNotifications';
import { useTheme } from './ThemeContext';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { setThemeMode } = useTheme();
  const [session, setSession] = useState(null);
  const [user, setUser] = useState(null);
  const [workspace, setWorkspace] = useState(null);
  const [workspaceError, setWorkspaceError] = useState('');
  const [apiOnline, setApiOnline] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadWorkspace = useCallback(
    async (activeSession) => {
      if (!activeSession?.access_token) {
        setWorkspace(null);
        setWorkspaceError('');
        return null;
      }

      try {
        const data = await api.getMe(activeSession.access_token);
        setWorkspace(data);
        setWorkspaceError('');
        setApiOnline(true);
        if (data?.preferences?.theme) {
          setThemeMode(data.preferences.theme);
        }
        // Automatically keep this device's push subscription synced to the account
        // whenever notification permission is already granted (no repeated enabling!).
        if (data?.preferences?.push_notifications) {
          silentSyncPushSubscription(activeSession.access_token).catch(() => {});
        }
        return data;
      } catch (err) {
        setWorkspaceError(err.message || 'Unable to connect to the LAKSHYA API.');
        setApiOnline(false);
        return null;
      }
    },
    [setThemeMode],
  );

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      setLoading(false);
      return undefined;
    }

    let mounted = true;

    supabase.auth.getSession().then(async ({ data }) => {
      if (!mounted) return;
      const initialSession = data?.session || null;
      setSession(initialSession);
      setUser(initialSession?.user || null);
      if (initialSession) {
        await loadWorkspace(initialSession);
      }
      setLoading(false);
    });

    const { data: subscription } = supabase.auth.onAuthStateChange(async (_event, nextSession) => {
      if (!mounted) return;
      setSession(nextSession);
      setUser(nextSession?.user || null);
      if (nextSession) {
        await loadWorkspace(nextSession);
      } else {
        setWorkspace(null);
        setWorkspaceError('');
      }
    });

    return () => {
      mounted = false;
      subscription?.subscription?.unsubscribe();
    };
  }, [loadWorkspace]);

  const signIn = async ({ email, password }) => {
    if (!supabase) throw new Error('Supabase is not configured.');
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) throw error;
    return data;
  };

  const signUp = async ({ fullName, email, password }) => {
    if (!supabase) throw new Error('Supabase is not configured.');
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: { full_name: fullName.trim() },
      },
    });
    if (error) throw error;
    return data;
  };

  const signOut = async () => {
    if (!supabase) return;
    const { error } = await supabase.auth.signOut();
    if (error) throw error;
  };

  const requestPasswordReset = async (email) => {
    if (!supabase) throw new Error('Supabase is not configured.');
    const redirectTo = `${window.location.origin}/reset-password`;
    const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo });
    if (error) throw error;
  };

  const updatePassword = async (password) => {
    if (!supabase) throw new Error('Supabase is not configured.');
    const { error } = await supabase.auth.updateUser({ password });
    if (error) throw error;
  };

  const refreshWorkspace = useCallback(() => loadWorkspace(session), [loadWorkspace, session]);

  return (
    <AuthContext.Provider
      value={{
        session,
        user,
        workspace,
        workspaceError,
        apiOnline,
        loading,
        isConfigured: isSupabaseConfigured,
        accessToken: session?.access_token || '',
        signIn,
        signUp,
        signOut,
        requestPasswordReset,
        updatePassword,
        refreshWorkspace,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
